import logging
import typing

import pydantic
import pydantic_settings
from haystack import Pipeline, component
from haystack.components.converters import OutputAdapter
from haystack.components.generators import OpenAIGenerator
from haystack.utils import Secret
from haystack_integrations.components.generators.google_ai import GoogleAIGeminiGenerator

from .json_converter import JsonConverter
from .jsonschema_output_validator import OutputValidator

logger = logging.getLogger(__name__)


class LLMSettings(pydantic_settings.BaseSettings):
    openai_api_token: typing.Optional[pydantic.SecretStr] = pydantic.Field(None, alias="OPENAI_API_TOKEN")
    openai_model: str = pydantic.Field("gpt-4o", alias="OPENAI_MODEL")

    google_api_token: typing.Optional[pydantic.SecretStr] = pydantic.Field(None, alias="GOOGLE_API_TOKEN")
    google_model: str = pydantic.Field("gemini-2.0-flash", alias="GOOGLE_MODEL")

    json_model: typing.Optional[str] = pydantic.Field(None, alias="JSON_MODEL")


def _get_llm_generator(settings: LLMSettings):
    if settings.openai_api_token:
        logger.info(f"Using OpenAI answer generator with model {settings.openai_model}")
        ag = AnswerGenerator(generator=OpenAIGenerator(api_key=Secret.from_token(settings.openai_api_token.get_secret_value()), model=settings.openai_model))

        if settings.json_model:
            logger.info(f"Using JSON answer generator with model {settings.json_model}")
            jg = AnswerGenerator(generator=OpenAIGenerator(api_key=Secret.from_token(settings.openai_api_token.get_secret_value()), model=settings.json_model))
            return ag, jg

        return ag, ag


    elif settings.google_api_token:
        logger.info(f"Using Google answer generator with model {settings.google_model}")
        ag = AnswerGenerator(generator=GoogleAIGeminiGenerator(api_key=Secret.from_token(settings.google_api_token.get_secret_value()), model=settings.google_model))
        return ag, ag
    else:
        raise ValueError("No valid API key found in environment variables.")


@component
class AnswerGenerator:

    def __init__(self, generator: typing.Union[OpenAIGenerator, GoogleAIGeminiGenerator]):
        self.generator = generator

    @component.output_types(replies=typing.List[str])
    def run(self, prompt: str):
        if isinstance(self.generator, OpenAIGenerator):
            return self.generator.run(prompt=prompt)
        if isinstance(self.generator, GoogleAIGeminiGenerator):
            return self.generator.run(parts=[prompt])


def _init_pipeline():
    pipeline = Pipeline(max_runs_per_component=5)
    generator, json_generator = _get_llm_generator(LLMSettings())
    json_converter = JsonConverter(json_generator)

    output_validator = OutputValidator()

    pipeline.add_component(name="llm", instance=generator)
    pipeline.add_component(name="llm_adapter", instance=OutputAdapter(template="{{ replies[0] }}", output_type=str))
    pipeline.add_component(name="json_converter", instance=json_converter)
    pipeline.add_component(name="output_validator", instance=output_validator)

    pipeline.connect("llm.replies", "llm_adapter")
    pipeline.connect("llm_adapter", "json_converter.answer")

    pipeline.connect("json_converter", "output_validator")
    pipeline.connect("output_validator.invalid_reply", "json_converter.invalid_reply")
    pipeline.connect("output_validator.error_message", "json_converter.error_message")
    return pipeline


class JsonAnswerGenerator:
    def __init__(self, system_prompt: str):
        self.system_prompt = system_prompt
        self.pipeline = _init_pipeline()

    def answer(self, question: str, schema: dict) -> typing.Union[dict, str]:
        task = f"{self.system_prompt} \n {question}"
        result = self.pipeline.run(
            {
                "llm": {"prompt": task},
                "json_converter": {"schema": schema, "question": question},
                "output_validator": {"schema": schema}}
        )
        return result.get("output_validator").get("valid_reply")
