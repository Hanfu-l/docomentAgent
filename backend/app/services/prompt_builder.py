from __future__ import annotations

import json
from typing import Any, Optional


def _render_structure(structure: Any) -> str:
    if structure is None:
        return ""
    if isinstance(structure, str):
        return structure
    if isinstance(structure, list):
        lines: list[str] = []
        for item in structure:
            if isinstance(item, str):
                lines.append(f"- {item}")
            elif isinstance(item, dict):
                title = str(item.get("title") or "")
                children = item.get("children")
                if title:
                    lines.append(f"- {title}")
                if isinstance(children, list):
                    for c in children:
                        lines.append(f"  - {c}")
        return "\n".join(lines)
    if isinstance(structure, dict):
        return json.dumps(structure, ensure_ascii=False)
    return str(structure)


def build_prompt(
    template_prompt: str,
    template_structure: Optional[Any],
    skill_blocks: list[tuple[str, str]],
    user_input: dict[str, Any],
) -> str:
    parts: list[str] = []
    parts.append("你是一个专业的文档写作助手。请输出Markdown，不要输出与结果无关的内容。")
    if template_structure is not None:
        parts.append("请严格按照以下文档结构生成：")
        parts.append(_render_structure(template_structure))
    if template_prompt:
        parts.append("模板规则：")
        parts.append(template_prompt)
    if skill_blocks:
        parts.append("可用技能：")
        for name, content in skill_blocks:
            parts.append(f"【{name}】")
            parts.append(content)
    parts.append("用户输入：")
    parts.append(json.dumps(user_input, ensure_ascii=False, indent=2))
    return "\n\n".join([p for p in parts if p.strip()])
