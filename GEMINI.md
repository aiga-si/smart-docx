# Gemini Collaboration Guidelines

This document outlines the best practices and conventions for contributing to the `smart-docx` project. Adhering to these guidelines will help maintain code quality, consistency, and readability.

## General Principles

- **Clarity is Key:** Write code that is easy to understand. Prioritize readability over cleverness.
- **Follow Existing Patterns:** Before adding new code, inspect the existing codebase to understand and replicate its style, structure, and patterns.

## Python Best Practices

### 1. Imports

To maintain clarity and avoid namespace pollution, **prefer importing modules directly** rather than individual classes or functions. This makes it immediately clear where a class or function comes from.

```python
# Good
import os
from smart_docx.templates import definitions

my_path = os.path.join("a", "b")
template_def = definitions.load_template_definition(...)
```

```python
# Avoid
from os.path import join
from smart_docx.templates.definitions import load_template_definition

my_path = join("a", "b")
template_def = load_template_definition(...)
```

### 2. Functions

- **Keep them concise:** Functions should be small and focused on a single responsibility.
- **Self-Explanatory Code:** Aim to make your functions self-documenting through clear naming and logic. Formal docstrings are not required for every function.

### 3. Commenting

- **Comment the "Why", Not the "What":** Comments should explain the reasoning or intent behind a piece of code, especially if the logic is complex or non-obvious. Avoid comments that simply restate what the code is doing.

```python
# Good
# Sort the fields to ensure dependencies are processed before the fields that rely on them.
sorted_field_definitions = sort_field_definitions(self.template_definition.fields)
```

```python
# Bad
# Sort the field definitions.
sorted_field_definitions = sort_field_definitions(self.template_definition.fields)
```

### 4. Typing

Always use [Python's type hints](https://docs.python.org/3/library/typing.html) for function arguments, return values, and variables. This improves code clarity and allows for static analysis.

### 5. Inheritance

- **Avoid Overuse:** Favor composition over inheritance where possible. Deep or complex inheritance hierarchies can make code difficult to reason about.
- **Use for "is-a" relationships:** Inheritance is appropriate when there is a clear "is-a" relationship (e.g., `TestSmartDocx` is a `unittest.TestCase`).

## Project-Specific Conventions

- **Configuration:** Project settings and environment variables are managed using `pydantic`. See `src/smart_docx/llm/json_answer_generator.py` for an example.
- **LLM Integration:** The project uses the `haystack` library to build and manage pipelines for interacting with Large Language Models.
- **Templating:** Text generation within templates uses `jinja2`, and the final `.docx` file is rendered with `docxtpl`.

## Testing

- **Write Tests:** All new features or bug fixes should be accompanied by tests.
- **Test Framework:** Tests are written using Python's built-in `unittest` framework.
- **File Location:** Place tests for a module in a corresponding file under the `tests/` directory.
