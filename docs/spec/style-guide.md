# Python 3.14 style guide
**Version 0.1.0** · Implementation companion to [Python architecture and bootstrap](python-bootstrap.md)

---

## AI READING INSTRUCTION

Read `[SPEC]` blocks as the project conventions for Python code.
Read `[NOTE]` blocks for context and examples.
Treat `[?]` blocks as unverified.

## 1. Language baseline

**[SPEC]**
- Write for Python 3.14. Do not add older-version shims or use Python 3.15-only features.
- Use built-in generics and native unions, such as `list[str]` and `str | None`.
- Use `collections.abc` for runtime interfaces such as `Iterable` and `Mapping`.
- Use PEP 695 syntax for new type parameters and aliases when it makes the type clearer.
- Prefer explicit types at module and public function boundaries. Avoid `Any` except at untyped external boundaries.

```python
from collections.abc import Iterable

type SectionName = str


def names(sections: Iterable[SectionName]) -> list[SectionName]:
    return list(sections)
```

## 2. Annotations and typing

**[SPEC]**
- Python 3.14 defers annotation evaluation. Do not add `from __future__ import annotations` or quote forward references by default.
- Use `typing.override` on methods that intentionally override a base method, and `typing.Self` for methods returning the current instance type when appropriate.
- Use `TypeIs[T]` only when `T` is assignable to the input type and the predicate returns true exactly for values of type `T`. Use `TypeGuard[str]` for a nonempty-string predicate over `object`, because false can still mean an empty string.
- `ReadOnly` applies to `TypedDict` items and is checked statically. A frozen dataclass prevents field reassignment, but it does not freeze a list stored in a field. Use immutable field values such as tuples when the contents must stay fixed.
- Do not add annotation introspection unless required. Use `annotationlib.get_annotations(..., format=Format.FORWARDREF)` if unresolved names must be preserved. Code that requests evaluated types still needs those names to resolve.

## 3. Data and I/O

**[SPEC]**
- Read manifests with `tomllib`. Validate parsed values before constructing typed records. Do not use `cast` as a substitute for validation.
- Prefer frozen dataclasses for validated immutable records. Use ordered tuples when deterministic order is part of the interface.
- Keep bytes at filesystem and subprocess boundaries. Convert to text with an explicit encoding at the boundary.
- Use `pathlib.Path` for paths and pass subprocess arguments as a sequence rather than a shell command string.
- Use `zip(..., strict=True)` when unequal input lengths indicate a programming error.
- Keep output deterministic and sequential where order is observable. Do not introduce concurrency without a demonstrated need.

## 4. Changelog

**[NOTE]**
- `0.1.0`: Added concise Python 3.14 language, typing, and I/O conventions.
