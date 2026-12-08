# EnvRef Audit

Open-source environment-variable contract audit utility for CI and local development.

The project is currently located in [open-source/envref-audit](open-source/envref-audit/README.md). It is a standalone open-source tool. See the linked documentation for installation, usage, testing and contribution information.

Current status: early public development; no claims of production adoption or external contributions.

## Install from a reviewed revision

Python 3.10+ and pip are required. Install the verified 0.6.0 development revision directly from GitHub (PyPI publication is not yet available):

```sh
python -m pip install "git+https://github.com/cpdlswl/envref-audit.git@bd710d8e1af9619136d9a870f3e24bfe6012c4e5#subdirectory=open-source/envref-audit"
envref-audit --help
```

For a new project, print a blank configuration template with `envref-audit . --template`. Review the output before saving to a new file. The scanner never copies values from .env files.

## Use as a GitHub Action

Add this step after checking out your project in an Ubuntu GitHub Actions job. It requires a non-secret `.env.example`. The action runs the bundled scanner without installing a PyPI package.

```yaml
- uses: actions/checkout@v4
- uses: cpdlswl/envref-audit@bd710d8e1af9619136d9a870f3e24bfe6012c4e5
  with:
    root: '.'
    strict: 'true'
```

The commit is pinned for reproducibility. Review the source before adopting it. The action currently supports Bash-based runners; Ubuntu is tested. Optional inputs: `example` (relative to root) and `baseline` (relative to workspace). The scanner is heuristic, not a full language parser or secret scanner.

[Consumer integration workflow](.github/workflows/envref-consumer.yml)
