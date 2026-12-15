import unittest

from scripts.issue_contract import REQUIRED_SECTIONS, missing_sections


class IssueContractTests(unittest.TestCase):
    def test_accepts_form_and_markdown_headings(self):
        for heading in ("##", "###"):
            with self.subTest(heading=heading):
                body = "\n\n".join(f"{heading} {title}\n\nDetail." for title in REQUIRED_SECTIONS)
                self.assertEqual(missing_sections(body), [])

    def test_flags_empty_sections_and_ignores_hidden_headings(self):
        body = """### Objective

Set a measurable baseline.

### Scope

_No response_

<!-- ### Dependencies
This text is hidden. -->

```markdown
### Acceptance criteria
A fenced heading is an example.
```

### Validation and evidence

<!-- Add evidence here. -->
"""
        self.assertEqual(
            missing_sections(body),
            ["Scope", "Dependencies", "Acceptance criteria", "Validation and evidence"],
        )
