# Noor Edu Studio Rules

- Never edit or patch the upstream `papermorph` skill (`C:\Users\mosta\.agents\skills\papermorph\`); extend it through `noor-edu-studio` templates, scripts, and references so upstream updates stay clean.
- Whenever building or upgrading Arabic RTL K-12 interactive books (such as in `papermorph-books`) or exporting Noor Arena curriculum packs, load and follow both the `papermorph` and `noor-edu-studio` skills.
- Keep copyrighted source PDFs, extracted page images, and review screenshots (`*.pdf`, `books/*/pages/`, `books/*/review/`) out of static output folders (`site/`) and out of Git version control.
- Keep Noor Arena competition grading, timers, random item draws, and parametric seed evaluation strictly server-side; never ship competition answer keys to client browsers.
- On Windows PowerShell 5.1, chain commands with `;` and check `$LASTEXITCODE` (never use `&&` or `||`), and use `\u2066...\u2069` Unicode isolates around mixed Arabic/LTR units, temperatures, and formulas.
