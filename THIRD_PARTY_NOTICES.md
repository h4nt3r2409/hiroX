# Third-party notices

hiroX is MIT-licensed (see `LICENSE`). It adapts and references the
following projects. The notices below are informational and do not change the
license of hiroX's original code or text.

## 1. Claude-BugHunter

- Source: https://github.com/elementalsouls/Claude-BugHunter
- Author: Sachin Sharma
- Code license: MIT
- Skill content license: Creative Commons Attribution 4.0 International
  (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/
- Copyright (c) 2026 Sachin Sharma

Adapted files:

- `skills/hx-hunt/references/hunting/*.md` (57 files)
- `skills/hx-hunt/references/platform/*.md` (11 files)
- `skills/hx-hunt/references/methods/*.md` (15 files)

Changes made:

- The YAML frontmatter was removed.
- The files were re-homed under hiroX's `hx-hunt` skill.
- A short hiroX write-back footer was appended.
- File names retain the original `hunt-*` / platform / method names for
  traceability.
- Technical content, payloads, tables, and citations are preserved. No claim is
  made that the original author endorses hiroX.

The MIT license text applicable to Claude-BugHunter's code is reproduced in
section 5 below, with its copyright line.

## 2. PayloadsAllTheThings

- Source: https://github.com/swisskyrepo/PayloadsAllTheThings
- Author: swisskyrepo and contributors
- License: MIT
- Copyright (c) swisskyrepo and contributors

Adapted files:

- `skills/hx-payloads/references/patt/*.md` (selected class README files)
- `skills/hx-payloads/references/patt/LICENSE` (upstream license)

Changes made:

- Selected class README files were copied and renamed to class slugs.
- A source/license header was added to each file.
- Payload content is preserved.

The hiroX payload cheatsheets under
`skills/hx-payloads/references/cheatsheets/` are original prose; they cite PATT
and Claude-BugHunter where relevant and reuse short payload strings.

## 3. bug-bounty-hunting-prompts (mdpsec)

- Source: https://github.com/mdpsec/bug-bounty-hunting-prompts
- Author: mdpsec
- License: MIT

hiroX's phase numbering, workspace split, handoff artifacts,
DIG/CANDIDATE/NA/MERGED vocabulary, and evidence-first gate structure are
inspired by this pack. The phase prompts in hiroX are original text
written for the `hx` CLI and the blackboard; they are not copies of the mdpsec
prompts. No private runner, helper, RAG corpus, or infrastructure is included.

## 4. Hartex

- Source: https://github.com/h4nt3r2409/hartex
- License: GNU Affero General Public License v3.0 (AGPL-3.0)
- Copyright the Hartex/ARTEX contributors

hiroX's orchestration model is inspired by Hartex's public architecture:
goal decomposition, a constraints registry, planner intents, stateless workers,
an asset/exploration graph, and coverage as a first-class concept. No Hartex
source code, prompt text, or documentation text is copied. hiroX is an
independent MIT-licensed implementation of those ideas as prompt-driven skills
and a stdlib Python CLI.

## 5. MIT license text

The following MIT text applies to the third-party MIT-licensed material listed
above, with the respective copyright holders:

```
MIT License

Copyright (c) 2026 Sachin Sharma (Claude-BugHunter)
Copyright (c) swisskyrepo and contributors (PayloadsAllTheThings)
Copyright (c) mdpsec (bug-bounty-hunting-prompts)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies
of the Software, and to permit persons to whom the Software is furnished to do
so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 6. CC BY 4.0 attribution

The Claude-BugHunter skill content adapted under `skills/hx-hunt/references/` is
licensed under CC BY 4.0. The attribution is:

> "Hunting technique content adapted from Claude-BugHunter by Sachin Sharma
> (https://github.com/elementalsouls/Claude-BugHunter), licensed under CC BY
> 4.0. Changes: frontmatter removed, files re-homed, and a hiroX
> write-back footer appended."

CC BY 4.0 full text: https://creativecommons.org/licenses/by/4.0/legalcode

## 7. Agent Skills standard

The `SKILL.md` layout follows the Agent Skills open standard
(https://agentskills.io/specification). No code or content is copied from the
standard; the format is used as a public specification.

## 8. No target data

This repository contains no target data, credentials, cookies, tokens, private
reports, or customer information. Workspaces created by `hx init` are private and
are excluded by a generated `.gitignore`.
