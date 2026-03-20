import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.core.crypto import encrypt_text
from app.db.models import (
    PublishStatus,
    Skill,
    SkillVersion,
    SystemModelConfig,
    Template,
    TemplateVersion,
    User,
    Visibility,
)


router = APIRouter()


class SkillBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    visibility: Visibility = Visibility.public


class SkillCreate(SkillBase):
    content: str = Field(min_length=1)


class SkillUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    visibility: Optional[Visibility] = None
    content: Optional[str] = None


class SkillOut(BaseModel):
    id: str
    name: str
    description: str
    tags: List[str]
    visibility: Visibility
    status: PublishStatus
    current_version: int
    content: str
    created_by: str
    created_at: datetime
    updated_at: datetime


def _skill_out(skill: Skill, content: str) -> SkillOut:
    return SkillOut(
        id=skill.id,
        name=skill.name,
        description=skill.description,
        tags=json.loads(skill.tags_json or "[]"),
        visibility=skill.visibility,
        status=skill.status,
        current_version=skill.current_version,
        content=content,
        created_by=skill.created_by,
        created_at=skill.created_at,
        updated_at=skill.updated_at,
    )


@router.get("/skills", response_model=List[SkillOut], dependencies=[Depends(require_admin)])
def list_skills(db: Session = Depends(get_db)) -> List[SkillOut]:
    skills = db.scalars(select(Skill).order_by(Skill.updated_at.desc())).all()
    if not skills:
        return []
    skill_ids = [s.id for s in skills]
    versions = db.scalars(select(SkillVersion).where(SkillVersion.skill_id.in_(skill_ids))).all()
    content_by_key = {(v.skill_id, v.version): v.content for v in versions}
    return [_skill_out(s, content_by_key.get((s.id, s.current_version), "")) for s in skills]


@router.post("/skills", response_model=SkillOut, status_code=status.HTTP_201_CREATED)
def create_skill(
    payload: SkillCreate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
) -> SkillOut:
    exists = db.scalar(select(Skill).where(Skill.name == payload.name, Skill.visibility == payload.visibility))
    if exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill name already exists")
    skill = Skill(
        name=payload.name,
        description=payload.description,
        tags_json=json.dumps(payload.tags, ensure_ascii=False),
        visibility=payload.visibility,
        status=PublishStatus.draft,
        current_version=1,
        created_by=admin_user.id,
    )
    version = SkillVersion(skill=skill, version=1, content=payload.content)
    db.add(skill)
    db.add(version)
    db.commit()
    db.refresh(skill)
    return _skill_out(skill, payload.content)


@router.get("/skills/{skill_id}", response_model=SkillOut, dependencies=[Depends(require_admin)])
def get_skill(skill_id: str, db: Session = Depends(get_db)) -> SkillOut:
    skill = db.scalar(select(Skill).where(Skill.id == skill_id))
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    version = db.scalar(
        select(SkillVersion).where(SkillVersion.skill_id == skill.id, SkillVersion.version == skill.current_version)
    )
    return _skill_out(skill, version.content if version else "")


@router.put("/skills/{skill_id}", response_model=SkillOut)
def update_skill(
    skill_id: str,
    payload: SkillUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
) -> SkillOut:
    skill = db.scalar(select(Skill).where(Skill.id == skill_id))
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    if payload.name is not None and payload.name != skill.name:
        exists = db.scalar(select(Skill).where(Skill.name == payload.name, Skill.visibility == (payload.visibility or skill.visibility)))
        if exists is not None and exists.id != skill.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill name already exists")
        skill.name = payload.name
    if payload.description is not None:
        skill.description = payload.description
    if payload.tags is not None:
        skill.tags_json = json.dumps(payload.tags, ensure_ascii=False)
    if payload.visibility is not None:
        skill.visibility = payload.visibility

    current_version = db.scalar(
        select(SkillVersion).where(SkillVersion.skill_id == skill.id, SkillVersion.version == skill.current_version)
    )
    current_content = current_version.content if current_version else ""
    new_content = payload.content if payload.content is not None else current_content
    if payload.content is not None and payload.content != current_content:
        if skill.status == PublishStatus.published:
            next_version = skill.current_version + 1
            db.add(SkillVersion(skill_id=skill.id, version=next_version, content=payload.content))
            skill.current_version = next_version
        else:
            if current_version is None:
                db.add(SkillVersion(skill_id=skill.id, version=skill.current_version, content=payload.content))
            else:
                current_version.content = payload.content
        new_content = payload.content

    db.add(skill)
    db.commit()
    db.refresh(skill)
    return _skill_out(skill, new_content)


@router.delete("/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(skill_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    skill = db.scalar(select(Skill).where(Skill.id == skill_id))
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    db.delete(skill)
    db.commit()


@router.post("/skills/{skill_id}/publish", response_model=SkillOut)
def publish_skill(skill_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> SkillOut:
    skill = db.scalar(select(Skill).where(Skill.id == skill_id))
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    skill.status = PublishStatus.published
    db.add(skill)
    db.commit()
    db.refresh(skill)
    version = db.scalar(
        select(SkillVersion).where(SkillVersion.skill_id == skill.id, SkillVersion.version == skill.current_version)
    )
    return _skill_out(skill, version.content if version else "")


class TemplateBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    purpose: str = ""
    visibility: Visibility = Visibility.public


class TemplateCreate(TemplateBase):
    structure: Optional[Any] = None
    prompt: str = ""


class TemplateUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    purpose: Optional[str] = None
    visibility: Optional[Visibility] = None
    structure: Optional[Any] = None
    prompt: Optional[str] = None


class TemplateOut(BaseModel):
    id: str
    name: str
    purpose: str
    visibility: Visibility
    status: PublishStatus
    current_version: int
    structure: Optional[Any]
    prompt: str
    created_by: str
    created_at: datetime
    updated_at: datetime


def _template_out(template: Template, version: Optional[TemplateVersion]) -> TemplateOut:
    structure = None
    prompt = ""
    if version is not None:
        structure = json.loads(version.structure_json) if version.structure_json and version.structure_json != "null" else None
        prompt = version.prompt or ""
    return TemplateOut(
        id=template.id,
        name=template.name,
        purpose=template.purpose,
        visibility=template.visibility,
        status=template.status,
        current_version=template.current_version,
        structure=structure,
        prompt=prompt,
        created_by=template.created_by,
        created_at=template.created_at,
        updated_at=template.updated_at,
    )


@router.get("/templates", response_model=List[TemplateOut], dependencies=[Depends(require_admin)])
def list_templates(db: Session = Depends(get_db)) -> List[TemplateOut]:
    templates = db.scalars(select(Template).order_by(Template.updated_at.desc())).all()
    if not templates:
        return []
    template_ids = [t.id for t in templates]
    versions = db.scalars(select(TemplateVersion).where(TemplateVersion.template_id.in_(template_ids))).all()
    by_key = {(v.template_id, v.version): v for v in versions}
    return [_template_out(t, by_key.get((t.id, t.current_version))) for t in templates]


@router.post("/templates", response_model=TemplateOut, status_code=status.HTTP_201_CREATED)
def create_template(
    payload: TemplateCreate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
) -> TemplateOut:
    exists = db.scalar(select(Template).where(Template.name == payload.name, Template.visibility == payload.visibility))
    if exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Template name already exists")
    template = Template(
        name=payload.name,
        purpose=payload.purpose,
        visibility=payload.visibility,
        status=PublishStatus.draft,
        current_version=1,
        created_by=admin_user.id,
    )
    version = TemplateVersion(
        template=template,
        version=1,
        structure_json=json.dumps(payload.structure, ensure_ascii=False) if payload.structure is not None else "null",
        prompt=payload.prompt,
    )
    db.add(template)
    db.add(version)
    db.commit()
    db.refresh(template)
    return _template_out(template, version)


@router.get("/templates/{template_id}", response_model=TemplateOut, dependencies=[Depends(require_admin)])
def get_template(template_id: str, db: Session = Depends(get_db)) -> TemplateOut:
    template = db.scalar(select(Template).where(Template.id == template_id))
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    version = db.scalar(
        select(TemplateVersion).where(
            TemplateVersion.template_id == template.id,
            TemplateVersion.version == template.current_version,
        )
    )
    return _template_out(template, version)


@router.put("/templates/{template_id}", response_model=TemplateOut)
def update_template(
    template_id: str,
    payload: TemplateUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> TemplateOut:
    template = db.scalar(select(Template).where(Template.id == template_id))
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    if payload.name is not None and payload.name != template.name:
        exists = db.scalar(
            select(Template).where(Template.name == payload.name, Template.visibility == (payload.visibility or template.visibility))
        )
        if exists is not None and exists.id != template.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Template name already exists")
        template.name = payload.name
    if payload.purpose is not None:
        template.purpose = payload.purpose
    if payload.visibility is not None:
        template.visibility = payload.visibility

    current_version = db.scalar(
        select(TemplateVersion).where(
            TemplateVersion.template_id == template.id,
            TemplateVersion.version == template.current_version,
        )
    )
    current_prompt = current_version.prompt if current_version else ""
    current_structure = current_version.structure_json if current_version else "null"
    new_prompt = payload.prompt if payload.prompt is not None else current_prompt
    new_structure_json = (
        json.dumps(payload.structure, ensure_ascii=False) if payload.structure is not None else current_structure
    )

    content_changed = (payload.prompt is not None and payload.prompt != current_prompt) or (
        payload.structure is not None and new_structure_json != current_structure
    )
    if content_changed:
        if template.status == PublishStatus.published:
            next_version = template.current_version + 1
            db.add(
                TemplateVersion(
                    template_id=template.id,
                    version=next_version,
                    structure_json=new_structure_json,
                    prompt=new_prompt,
                )
            )
            template.current_version = next_version
        else:
            if current_version is None:
                db.add(
                    TemplateVersion(
                        template_id=template.id,
                        version=template.current_version,
                        structure_json=new_structure_json,
                        prompt=new_prompt,
                    )
                )
            else:
                current_version.structure_json = new_structure_json
                current_version.prompt = new_prompt

    db.add(template)
    db.commit()
    db.refresh(template)
    version = db.scalar(
        select(TemplateVersion).where(
            TemplateVersion.template_id == template.id,
            TemplateVersion.version == template.current_version,
        )
    )
    return _template_out(template, version)


@router.delete("/templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(template_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    template = db.scalar(select(Template).where(Template.id == template_id))
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    db.delete(template)
    db.commit()


@router.post("/templates/{template_id}/publish", response_model=TemplateOut)
def publish_template(template_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> TemplateOut:
    template = db.scalar(select(Template).where(Template.id == template_id))
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    template.status = PublishStatus.published
    db.add(template)
    db.commit()
    db.refresh(template)
    version = db.scalar(
        select(TemplateVersion).where(
            TemplateVersion.template_id == template.id,
            TemplateVersion.version == template.current_version,
        )
    )
    return _template_out(template, version)


class SystemModelConfigOut(BaseModel):
    provider: str
    base_url: str
    model_name: str
    default_params: Dict[str, Any]
    updated_at: Optional[datetime]


class SystemModelConfigUpdate(BaseModel):
    provider: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    default_params: Optional[Dict[str, Any]] = None


@router.get("/system/model-config", response_model=SystemModelConfigOut, dependencies=[Depends(require_admin)])
def get_model_config(db: Session = Depends(get_db)) -> SystemModelConfigOut:
    cfg = db.get(SystemModelConfig, 1)
    if cfg is None:
        cfg = SystemModelConfig(id=1)
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return SystemModelConfigOut(
        provider=cfg.provider,
        base_url=cfg.base_url,
        model_name=cfg.model_name,
        default_params=json.loads(cfg.default_params_json or "{}"),
        updated_at=cfg.updated_at,
    )


@router.put("/system/model-config", response_model=SystemModelConfigOut)
def update_model_config(
    payload: SystemModelConfigUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> SystemModelConfigOut:
    cfg = db.get(SystemModelConfig, 1)
    if cfg is None:
        cfg = SystemModelConfig(id=1)
        db.add(cfg)
        db.flush()
    if payload.provider is not None:
        cfg.provider = payload.provider
    if payload.base_url is not None:
        cfg.base_url = payload.base_url
    if payload.model_name is not None:
        cfg.model_name = payload.model_name
    if payload.default_params is not None:
        cfg.default_params_json = json.dumps(payload.default_params, ensure_ascii=False)
    if payload.api_key is not None:
        cfg.encrypted_api_key = encrypt_text(payload.api_key)
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return SystemModelConfigOut(
        provider=cfg.provider,
        base_url=cfg.base_url,
        model_name=cfg.model_name,
        default_params=json.loads(cfg.default_params_json or "{}"),
        updated_at=cfg.updated_at,
    )
