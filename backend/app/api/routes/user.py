import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.crypto import decrypt_text
from app.db.models import (
    Agent,
    AgentSkillRef,
    AgentTemplateRef,
    Generation,
    GenerationStatus,
    PublishStatus,
    Skill,
    SkillVersion,
    SystemModelConfig,
    Template,
    TemplateVersion,
    User,
    Visibility,
)
from app.services.prompt_builder import build_prompt
from app.services.siliconflow_client import SiliconFlowClient, SiliconFlowError, parse_params


router = APIRouter()


class SkillCatalogOut(BaseModel):
    skill_id: str
    skill_version_id: str
    name: str
    description: str
    tags: List[str]
    visibility: Visibility
    version: int


@router.get("/catalog/skills", response_model=List[SkillCatalogOut])
def catalog_skills(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> List[SkillCatalogOut]:
    skills = db.scalars(
        select(Skill).where(
            Skill.status == PublishStatus.published,
            (Skill.visibility == Visibility.public) | (Skill.created_by == current_user.id),
        )
    ).all()
    if not skills:
        return []
    skill_ids = [s.id for s in skills]
    versions = db.scalars(select(SkillVersion).where(SkillVersion.skill_id.in_(skill_ids))).all()
    by_key = {(v.skill_id, v.version): v for v in versions}
    out: List[SkillCatalogOut] = []
    for s in skills:
        v = by_key.get((s.id, s.current_version))
        if v is None:
            continue
        out.append(
            SkillCatalogOut(
                skill_id=s.id,
                skill_version_id=v.id,
                name=s.name,
                description=s.description,
                tags=json.loads(s.tags_json or "[]"),
                visibility=s.visibility,
                version=v.version,
            )
        )
    return out


class TemplateCatalogOut(BaseModel):
    template_id: str
    template_version_id: str
    name: str
    purpose: str
    visibility: Visibility
    version: int


@router.get("/catalog/templates", response_model=List[TemplateCatalogOut])
def catalog_templates(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> List[TemplateCatalogOut]:
    templates = db.scalars(
        select(Template).where(
            Template.status == PublishStatus.published,
            (Template.visibility == Visibility.public) | (Template.created_by == current_user.id),
        )
    ).all()
    if not templates:
        return []
    template_ids = [t.id for t in templates]
    versions = db.scalars(select(TemplateVersion).where(TemplateVersion.template_id.in_(template_ids))).all()
    by_key = {(v.template_id, v.version): v for v in versions}
    out: List[TemplateCatalogOut] = []
    for t in templates:
        v = by_key.get((t.id, t.current_version))
        if v is None:
            continue
        out.append(
            TemplateCatalogOut(
                template_id=t.id,
                template_version_id=v.id,
                name=t.name,
                purpose=t.purpose,
                visibility=t.visibility,
                version=v.version,
            )
        )
    return out


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    template_version_id: str
    skill_version_ids: List[str] = Field(default_factory=list)
    model_overrides: Dict[str, Any] = Field(default_factory=dict)


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    template_version_id: Optional[str] = None
    skill_version_ids: Optional[List[str]] = None
    model_overrides: Optional[Dict[str, Any]] = None


class AgentOut(BaseModel):
    id: str
    name: str
    description: str
    template_version_id: str
    skill_version_ids: List[str]
    model_overrides: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


def _agent_out(agent: Agent, template_version_id: str, skill_version_ids: List[str]) -> AgentOut:
    return AgentOut(
        id=agent.id,
        name=agent.name,
        description=agent.description,
        template_version_id=template_version_id,
        skill_version_ids=skill_version_ids,
        model_overrides=json.loads(agent.model_overrides_json or "{}"),
        created_at=agent.created_at,
        updated_at=agent.updated_at,
    )


@router.get("/agents", response_model=List[AgentOut])
def list_agents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> List[AgentOut]:
    agents = db.scalars(select(Agent).where(Agent.user_id == current_user.id).order_by(Agent.updated_at.desc())).all()
    if not agents:
        return []
    agent_ids = [a.id for a in agents]
    trefs = db.scalars(select(AgentTemplateRef).where(AgentTemplateRef.agent_id.in_(agent_ids))).all()
    srefs = db.scalars(select(AgentSkillRef).where(AgentSkillRef.agent_id.in_(agent_ids))).all()
    template_by_agent = {t.agent_id: t.template_version_id for t in trefs}
    skills_by_agent: Dict[str, List[Tuple[int, str]]] = {}
    for r in srefs:
        skills_by_agent.setdefault(r.agent_id, []).append((r.order_index, r.skill_version_id))
    out: List[AgentOut] = []
    for a in agents:
        tv = template_by_agent.get(a.id, "")
        sv = [x[1] for x in sorted(skills_by_agent.get(a.id, []), key=lambda i: i[0])]
        out.append(_agent_out(a, tv, sv))
    return out


@router.post("/agents", response_model=AgentOut, status_code=status.HTTP_201_CREATED)
def create_agent(
    payload: AgentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AgentOut:
    template_version = db.scalar(select(TemplateVersion).where(TemplateVersion.id == payload.template_version_id))
    if template_version is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid template_version_id")

    agent = Agent(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        model_overrides_json=json.dumps(payload.model_overrides, ensure_ascii=False),
    )
    db.add(agent)
    db.flush()

    db.add(AgentTemplateRef(agent_id=agent.id, template_version_id=payload.template_version_id))
    for idx, sv_id in enumerate(payload.skill_version_ids):
        sv = db.scalar(select(SkillVersion).where(SkillVersion.id == sv_id))
        if sv is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid skill_version_id: {sv_id}")
        db.add(AgentSkillRef(agent_id=agent.id, skill_version_id=sv_id, order_index=idx))

    db.commit()
    db.refresh(agent)
    return _agent_out(agent, payload.template_version_id, payload.skill_version_ids)


@router.get("/agents/{agent_id}", response_model=AgentOut)
def get_agent(agent_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> AgentOut:
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.user_id == current_user.id))
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    t_ref = db.get(AgentTemplateRef, agent.id)
    s_refs = db.scalars(select(AgentSkillRef).where(AgentSkillRef.agent_id == agent.id)).all()
    skill_ids = [x.skill_version_id for x in sorted(s_refs, key=lambda r: r.order_index)]
    return _agent_out(agent, t_ref.template_version_id if t_ref else "", skill_ids)


@router.put("/agents/{agent_id}", response_model=AgentOut)
def update_agent(
    agent_id: str,
    payload: AgentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AgentOut:
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.user_id == current_user.id))
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    if payload.name is not None:
        agent.name = payload.name
    if payload.description is not None:
        agent.description = payload.description
    if payload.model_overrides is not None:
        agent.model_overrides_json = json.dumps(payload.model_overrides, ensure_ascii=False)

    t_ref = db.get(AgentTemplateRef, agent.id)
    if payload.template_version_id is not None:
        template_version = db.scalar(select(TemplateVersion).where(TemplateVersion.id == payload.template_version_id))
        if template_version is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid template_version_id")
        if t_ref is None:
            db.add(AgentTemplateRef(agent_id=agent.id, template_version_id=payload.template_version_id))
        else:
            t_ref.template_version_id = payload.template_version_id

    if payload.skill_version_ids is not None:
        db.query(AgentSkillRef).where(AgentSkillRef.agent_id == agent.id).delete()
        for idx, sv_id in enumerate(payload.skill_version_ids):
            sv = db.scalar(select(SkillVersion).where(SkillVersion.id == sv_id))
            if sv is None:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid skill_version_id: {sv_id}")
            db.add(AgentSkillRef(agent_id=agent.id, skill_version_id=sv_id, order_index=idx))

    db.add(agent)
    db.commit()
    db.refresh(agent)

    t_ref = db.get(AgentTemplateRef, agent.id)
    s_refs = db.scalars(select(AgentSkillRef).where(AgentSkillRef.agent_id == agent.id)).all()
    skill_ids = [x.skill_version_id for x in sorted(s_refs, key=lambda r: r.order_index)]
    return _agent_out(agent, t_ref.template_version_id if t_ref else "", skill_ids)


@router.delete("/agents/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_agent(agent_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> None:
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.user_id == current_user.id))
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    db.delete(agent)
    db.commit()


class GenerateRequest(BaseModel):
    topic: str = Field(min_length=1)
    background: str = ""
    attachment_text: str = ""
    instruction: str = ""


class GenerateResponse(BaseModel):
    generation_id: str
    output_md: str


@router.post("/agents/{agent_id}/generate", response_model=GenerateResponse)
async def generate(
    agent_id: str,
    payload: GenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GenerateResponse:
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.user_id == current_user.id))
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    t_ref = db.get(AgentTemplateRef, agent.id)
    if t_ref is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Agent has no template")
    template_version = db.scalar(select(TemplateVersion).where(TemplateVersion.id == t_ref.template_version_id))
    if template_version is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Template version not found")
    template = db.scalar(select(Template).where(Template.id == template_version.template_id))
    if template is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Template not found")

    s_refs = db.scalars(select(AgentSkillRef).where(AgentSkillRef.agent_id == agent.id)).all()
    s_refs_sorted = sorted(s_refs, key=lambda r: r.order_index)
    skill_version_ids = [r.skill_version_id for r in s_refs_sorted]
    skill_versions = db.scalars(select(SkillVersion).where(SkillVersion.id.in_(skill_version_ids))).all() if skill_version_ids else []
    skill_by_version_id = {v.id: v for v in skill_versions}
    skill_ids = list({v.skill_id for v in skill_versions})
    skills = db.scalars(select(Skill).where(Skill.id.in_(skill_ids))).all() if skill_ids else []
    skill_name_by_id = {s.id: s.name for s in skills}
    skill_blocks: List[Tuple[str, str]] = []
    for sv_id in skill_version_ids:
        v = skill_by_version_id.get(sv_id)
        if v is None:
            continue
        skill_blocks.append((skill_name_by_id.get(v.skill_id, "Skill"), v.content))

    structure = json.loads(template_version.structure_json) if template_version.structure_json and template_version.structure_json != "null" else None
    user_input = {
        "topic": payload.topic,
        "background": payload.background,
        "attachment_text": payload.attachment_text,
        "instruction": payload.instruction,
        "agent": {"id": agent.id, "name": agent.name},
        "template": {"id": template.id, "name": template.name, "version": template_version.version},
        "skills": [{"version_id": sv_id} for sv_id in skill_version_ids],
    }
    prompt = build_prompt(template_prompt=template_version.prompt or "", template_structure=structure, skill_blocks=skill_blocks, user_input=user_input)

    cfg = db.get(SystemModelConfig, 1)
    if cfg is None or not cfg.base_url or not cfg.encrypted_api_key or not cfg.model_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Model config is incomplete")
    api_key = decrypt_text(cfg.encrypted_api_key)
    params = parse_params(cfg.default_params_json, agent.model_overrides_json)
    temperature = params.get("temperature")
    max_tokens = params.get("max_tokens")
    timeout_s = float(params.get("timeout_s") or 60.0)

    started = time.perf_counter()
    generation = Generation(
        agent_id=agent.id,
        user_id=current_user.id,
        input_json=json.dumps(payload.model_dump(), ensure_ascii=False),
        prompt_snapshot=prompt,
        output_md="",
        status=GenerationStatus.failed,
        usage_json="{}",
        latency_ms=0,
    )
    db.add(generation)
    db.flush()

    client = SiliconFlowClient(base_url=cfg.base_url, api_key=api_key)
    try:
        output, usage = await client.chat_completion(
            model=cfg.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=float(temperature) if temperature is not None else None,
            max_tokens=int(max_tokens) if max_tokens is not None else None,
            timeout_s=timeout_s,
        )
        generation.output_md = output
        generation.status = GenerationStatus.success
        generation.usage_json = json.dumps(usage, ensure_ascii=False)
    except (SiliconFlowError, Exception) as e:
        generation.output_md = ""
        generation.status = GenerationStatus.failed
        generation.usage_json = json.dumps({"error": str(e)}, ensure_ascii=False)
    finally:
        generation.latency_ms = int((time.perf_counter() - started) * 1000)
        db.add(generation)
        db.commit()
        db.refresh(generation)

    if generation.status != GenerationStatus.success:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Model generation failed")
    return GenerateResponse(generation_id=generation.id, output_md=generation.output_md)


class GenerationOut(BaseModel):
    id: str
    agent_id: str
    input: Dict[str, Any]
    output_md: str
    status: GenerationStatus
    usage: Dict[str, Any]
    latency_ms: int
    created_at: datetime


@router.get("/generations", response_model=List[GenerationOut])
def list_generations(
    agent_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[GenerationOut]:
    q = select(Generation).where(Generation.user_id == current_user.id).order_by(Generation.created_at.desc())
    if agent_id:
        q = q.where(Generation.agent_id == agent_id)
    gens = db.scalars(q).all()
    out: List[GenerationOut] = []
    for g in gens:
        out.append(
            GenerationOut(
                id=g.id,
                agent_id=g.agent_id,
                input=json.loads(g.input_json or "{}"),
                output_md=g.output_md,
                status=g.status,
                usage=json.loads(g.usage_json or "{}"),
                latency_ms=g.latency_ms,
                created_at=g.created_at,
            )
        )
    return out


@router.get("/generations/{generation_id}", response_model=GenerationOut)
def get_generation(
    generation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GenerationOut:
    g = db.scalar(select(Generation).where(Generation.id == generation_id, Generation.user_id == current_user.id))
    if g is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Generation not found")
    return GenerationOut(
        id=g.id,
        agent_id=g.agent_id,
        input=json.loads(g.input_json or "{}"),
        output_md=g.output_md,
        status=g.status,
        usage=json.loads(g.usage_json or "{}"),
        latency_ms=g.latency_ms,
        created_at=g.created_at,
    )
