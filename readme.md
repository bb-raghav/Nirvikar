# NIRVIKAR – GAT Hackathon | Global Academy of Technology

Welcome to the official repository of **NIRVIKAR (निर्विकार)**, our project for the GAT Hackathon at Global Academy of Technology.

This repository serves as the central workspace for our team's research, collaboration, code management, documentation, and project development.

## Project Information

- **Event:** GAT Hackathon
- **Institution:** Global Academy of Technology
- **Team:** [Team Name]
- **Team Leader:** [Team Leader Name]
- **Project Name:** NIRVIKAR
- **Domain:** Food Safety, Health and Sustainability

## About NIRVIKAR

NIRVIKAR aims to contribute towards a safer, more transparent, and sustainable food ecosystem through technology-driven solutions.

The platform focuses on food safety, consumer awareness, government surveillance, resource recovery, and improved coordination across the food supply chain.

## Key Features

### 1. Food Safety and Consumer Protection
- Food product verification and consumer safety.
- Food safety complaint reporting and government surveillance.
- Laboratory and testing centre integration.

### 2. Food Supply Chain Management
- Food supplier management and verification.
- Cold-chain monitoring and management.
- Improved visibility across the food supply chain.

### 3. Food Waste Recovery and Redistribution
- Smart food waste recovery and redistribution.
- Farmer support and agricultural waste recovery.
- Promoting efficient resource utilisation.

### 4. Government Services and Public Welfare
- Integration of relevant government schemes.
- Access to public welfare services.
- Improved communication between citizens and authorities.

### 5. Sustainability and Public Awareness
- Circular economy and packaging management.
- Carbon and sustainability intelligence.
- Nutrition, health, and public awareness.
- Child-friendly educational resources.

### 6. Accessibility and User Experience
- Easy navigation and intuitive interface.
- Accessible information and services.
- User-friendly experience for different communities.

## Current Development Status

The project is under research and development. The exact implementation scope, technology stack, architecture, and individual feature priorities will evolve as development progresses.

## Technology Stack

To be finalized based on project requirements and implementation feasibility.

## Getting Started

### 1. Clone the Repository

Make sure Git is installed on your system.

```bash
git clone <repository-url>
```

Navigate into the repository:

```bash
cd <repository-folder>
```

### 2. Configure Git

```bash
git config --global user.name "Your Name"
git config --global user.email "your-email@example.com"
```

### 3. Create Your Own Branch

Do not work directly on the `main` branch.

```bash
git checkout -b feature/your-feature-name
```

Example:

```bash
git checkout -b feature/frontend
```

## Git Collaboration Workflow

1. Pull the latest changes before starting work.
2. Create or switch to your assigned feature branch.
3. Make your changes.
4. Test your implementation.
5. Stage and commit your changes.
6. Push your branch to GitHub.
7. Create a Pull Request targeting `main`.
8. Get the changes reviewed before merging.

### Common Git Commands

| Command | Purpose |
|---|---|
| `git status` | Check current changes |
| `git branch` | View local branches |
| `git pull origin main` | Pull latest main branch |
| `git checkout <branch>` | Switch branches |
| `git add .` | Stage changes |
| `git commit -m "message"` | Commit changes |
| `git push origin <branch>` | Push your branch |
| `git log --oneline` | View commit history |

## Avoiding Merge Conflicts

- **Never push directly to `main`.** Use feature branches.
- **Pull frequently.** Keep your branch updated.
- **Communicate before editing shared files.**
- **Keep commits small and meaningful.**
- **Avoid overwriting existing work.**
- **Avoid unnecessary file renaming or restructuring.**
- **Use Pull Requests** to review changes before merging.

### How to Resolve a Merge Conflict

1. Run `git status` to identify conflicting files.
2. Open the files and locate the conflict markers.
3. Compare both versions and decide which changes to retain.
4. Remove the conflict markers.
5. Stage the resolved files:

```bash
git add .
```

6. Complete the merge:

```bash
git commit
```

**Important:** Never blindly accept incoming or current changes. Understand what you're replacing before resolving conflicts.

## Commit Message Guidelines

Use descriptive and consistent commit messages.

```bash
git commit -m "feat: implement product verification"
git commit -m "fix: resolve API validation issue"
git commit -m "docs: update README"
git commit -m "refactor: improve backend structure"
```

Suggested prefixes:

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `refactor:` Code restructuring
- `chore:` Maintenance and configuration

---

*NIRVIKAR — Towards a safer, smarter, and more sustainable food ecosystem.*
