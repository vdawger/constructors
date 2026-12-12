# Contributing

Fork the repo, work on a branch, and open a pull request against `main`. `main` only accepts pull requests from contributors, and the maintainer reviews every one.

- Run the CI script for each area you change before you open the pull request: `bash cad/solidcraft/ci.sh` for CAD, `bash pcb/ci.sh` for the boards, and `npm run ci` in `site/` or `store-api/`.
- Commit source only. Designs, STLs, renders, laser files, gerbers, videos and datasheet PDFs are generated or downloaded, and `.gitignore` keeps them out.
- New CAD values go in `cad/params.py`; leave the released v0.4 values alone and add `V05_` names instead.
- Never commit keys, tokens or `.dev.vars`.

Contributions are licensed under the repo's licences: MIT for software and firmware (`LICENSE`), CERN-OHL-P v2 for hardware (`LICENSE-HARDWARE`).
