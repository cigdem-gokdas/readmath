# readmath

A Claude skill that designs GitHub READMEs, for profiles and for projects. It reads the account or runs the project first, asks a few questions about the person, and draws every picture with maths and code.

Its first rule: say what the page does not already show. No contribution graphs, no cards for pinned repos, no star counters.

```bash
claude plugin marketplace add cigdem-gokdas/readmath
claude plugin install readmath@readmath
```

Needs Python 3.9+, standard library only. Screenshots need Chrome, Edge or Chromium. Under construction: the full README, made with readmath itself, comes next.

Apache-2.0, see [LICENSE](LICENSE). Bundled fonts: SIL Open Font License.
