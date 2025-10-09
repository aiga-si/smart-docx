import logging
import typing
from dataclasses import dataclass
from typing import Any

import jinja2

from .definitions import TemplateDefinition, SourceType, sort_field_definitions
from ..llm.json_answer_generator import JsonAnswerGenerator

logger = logging.getLogger(__name__)


@dataclass
class Field:
    id: str
    value: Any
    style: dict[str, Any] = None


class TemplateFieldsGenerator:
    def __init__(self,
                 template_definition: TemplateDefinition,
                 inputs: typing.Dict[str, Any]):
        self.template_definition = template_definition
        self.inputs = {k: v for k, v in inputs.items()}
        self.field_definitions_map = {fd.id: fd for fd in self.template_definition.fields}
        self.answer_generator = JsonAnswerGenerator(system_prompt=template_definition.instructions)

    @staticmethod
    def _render_field_instructions(instructions: str, ctx: typing.Dict[str, typing.Any]) -> str:
        return jinja2.Template(instructions).render(ctx)

    def generate_template_fields(self) -> typing.List[Field]:
        context = self.inputs.copy()

        template_fields = []
        for field_id, val in context.items():
            field_def = self.field_definitions_map[field_id]
            if field_def.style_options:
                template_fields.append(Field(id=field_id, value=val, style=field_def.style_options.model_dump()))
            else:
                template_fields.append(Field(id=field_id, value=val))

        # sort them, since some may have dependencies on others
        sorted_field_definitions = sort_field_definitions(self.template_definition.fields)

        for field_def in sorted_field_definitions:
            if field_def.source != SourceType.AUTO:
                continue

            field_instructions = field_def.instructions
            field_context = {dep_id: context[dep_id] for dep_id in field_def.dependencies}

            if field_context:
                field_instructions = self._render_field_instructions(field_def.instructions, field_context)

            logger.info(f"Generating value for field {field_def.id}, instructions: {field_instructions}, context: {field_context}")
            field_value = self.answer_generator.answer(field_instructions, field_def.value)

            logger.info(f"Generated value for field {field_def.id}, value: {field_value}")
            style_dict = field_def.style_options.model_dump() if field_def.style_options else {}
            template_field = Field(id=field_def.id, value=field_value, style=style_dict)

            context[field_def.id] = template_field.value
            template_fields.append(template_field)

        return template_fields
