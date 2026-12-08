# EnvRef Audit

Open-source environment-variable contract audit utility for CI and local development.

The project is currently located in [open-source/envref-audit](open-source/envref-audit/README.md). It is a standalone tool, not EE217 course material. See the linked documentation for installation, usage, testing and contribution information.

Current status: early public development; no claims of production adoption or external contributions.

## Use as a GitHub Action

Add this step after checking out your project in an Ubuntu GitHub Actions job. It requires a non-secret `.env.example`. The action runs the bundled scanner without installing a PyPI package.

```yaml
- uses: actions/checkout@v4
- uses: cpdlswl/EE217@e4e4b2ee94cfe0c1e4915356c69faf41b138c629
  with:
    root: '.'
    strict: 'true'
```

The commit is pinned for reproducibility. Review the source before adopting it. The action currently supports Bash-based runners; Ubuntu is tested. Optional inputs: `example` (relative to root) and `baseline` (relative to workspace). The scanner is heuristic, not a full language parser or secret scanner.

[Consumer integration workflow](.github/workflows/envref-consumer.yml)
