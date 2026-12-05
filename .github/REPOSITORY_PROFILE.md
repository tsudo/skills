# Repository Profile

Profile: content

This repository publishes content. The content profile treats CI as not applicable
unless a validation command is deliberately added.

This repository adds one. `.github/workflows/validate.yml` runs on every pull request
and every push to `main`, because a skills repository can ship a broken unit that
looks fine in review. It runs `agentskills validate` on every skill; checks for
absolute paths, outward references, licence and copyright notices, SPDX identifiers
on bundled files, and stray sync-conflict files; tests and runs the OpenAI plugin
package checks; and builds the install archives. The deviation is deliberate, not
an oversight.
