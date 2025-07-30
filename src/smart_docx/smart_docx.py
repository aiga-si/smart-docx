import typing
from os import PathLike

from docxtpl import DocxTemplate

from .templates.definitions import TemplateDefinition
from .templates.fields_generation import TemplateFieldsGenerator, Field


def _fields_to_dict(fields: typing.List[Field]) -> typing.Dict[str, typing.Any]:
    return {field.id: field.value for field in fields}


class SmartDocx:
    def __init__(self, template_definition: TemplateDefinition, template_file: typing.Union[typing.IO[bytes], str, PathLike]):
        self.generated_fields = None
        self.template_definition = template_definition
        self.template_file = template_file
        self.docx = None

    def render(self, inputs: typing.Dict[str, typing.Any]):
        self.template_definition.validate_template(template_file=self.template_file, inputs=inputs)
        generator = TemplateFieldsGenerator(template_definition=self.template_definition, inputs=inputs)
        fields = generator.generate_template_fields()

        self.generated_fields = _fields_to_dict(fields)
        self.docx = DocxTemplate(self.template_file)
        self.docx.render(self.generated_fields)

    def generated_field(self) -> dict[str, typing.Any]:
        return self.generated_fields

    def save(self, filename: typing.Union[typing.IO[bytes], str, PathLike]):
        if not self.docx and not self.docx.is_rendered:
            raise ValueError("Document has not yet been rendered")
        self.docx.save(filename)
