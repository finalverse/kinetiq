# Implementation log

- Compared clean forks, inventoried packages, model cards, notebooks, browser
  widgets, release dependencies and history. Archived 69a73d4 for baseline tests.
- Installed the original wheel with all and dev extras. First collection lacked
  pyrender. Installing it revealed an OSMesa dependency. Retried with the Darwin
  OpenGL loader and Homebrew LLVM. Downloaded v4 Head, Body and GLR Edge to
  a separate cache and checked dimensions.
- Created feat/finalverse-kinetiq-rebrand. Kept both origins and main intact.
