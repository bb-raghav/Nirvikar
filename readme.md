# GAT Hackathon – Global Academy of Technology

Welcome to our team's official repository for the **GAT Hackathon at Global Academy of Technology**.

This repository has been created as part of our pre-hackathon preparation. It will serve as our central workspace for collaboration, code management, documentation, research, and project development during the hackathon.

## Project Information

- **Event:** GAT Hackathon
- **Institution:** Global Academy of Technology
- **Team:** [Team Name]
- **Team Leader:** [Team Leader Name]
- **Project Name:** To be decided
- **Problem Statement:** Not yet finalized

The team is currently exploring three broad domains provided for the hackathon. The final problem statement, project scope, technology stack, and implementation plan will be decided after further research and evaluation.

## Domains Under Consideration

### 1. Sustainability

Build solutions that accelerate India's transition toward clean, resource-efficient, and climate-resilient communities by supporting environmental sustainability, responsible resource use, and long-term ecological well-being.

### 2. Health

Build technology-driven solutions that improve overall well-being by enhancing access, affordability, and quality of healthcare and community support services for all.

### 3. Connectivity

Build innovative solutions that strengthen the link between people and government by improving access, communication, transparency, and service delivery across all communities—rural and urban.

## Current Preparation

At this stage, the team is focused on:

- Exploring potential problem areas within the three domains.
- Researching existing systems, challenges, and gaps.
- Identifying problems that can be addressed through practical technology-driven solutions.
- Evaluating the feasibility of potential ideas within the hackathon timeframe.

**No domain or problem statement has been finalized yet.** This repository will be updated as the team progresses through research and planning.

## Getting Started

### 1. Clone the Repository

Make sure Git is installed on your system.

Open your terminal and execute:

```bash
git clone <repository-url>
```

Navigate into the repository:

```bash
cd <repository-folder>
```

### 2. Configure Git

Set up your Git identity if you haven't already:

```bash
git config --global user.name "Your Name"
git config --global user.email "your-email@example.com"
```

### 3. Create Your Own Branch

Do not work directly on the `main` branch.

Create a separate branch for your contributions:

```bash
git checkout -b feature/your-feature-name
```

Example:

```bash
git checkout -b feature/frontend
```

## Git Collaboration Workflow

Follow this workflow throughout the hackathon:

1. Pull the latest changes before starting work.
2. Create or switch to your assigned feature branch.
3. Make your changes.
4. Test your implementation.
5. Stage and commit your changes.
6. Push your branch to GitHub.
7. Create a Pull Request targeting `main`.
8. Get the changes reviewed before merging them.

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

Merge conflicts can waste valuable hackathon time. Follow these practices to minimise them:

- **Never push directly to `main`.** Use feature branches.
- **Pull frequently.** Keep your branch updated with the latest changes.
- **Communicate before editing shared files.** Avoid multiple people modifying the same files simultaneously.
- **Keep commits small and meaningful.** This makes debugging and reviewing easier.
- **Don't overwrite existing work.** Check what others have committed before modifying shared components.
- **Avoid unnecessary file renaming or restructuring.** Especially when other team members are actively working.
- **Use Pull Requests.** Review changes before merging them into `main`.

### How to Resolve a Merge Conflict

If Git reports a conflict:

1. Run `git status` to identify conflicting files.
2. Open the files and locate the conflict markers.
3. Compare both versions and decide which changes should be retained.
4. Remove the conflict markers after resolving the changes.
5. Stage the resolved files:

```bash
git add .
```

6. Complete the merge:

```bash
git commit
```

**Important:** Never blindly accept incoming or current changes. Understand what you're replacing before resolving a conflict.

## Commit Message Guidelines

Keep commit messages descriptive and consistent.

```bash
git commit -m "feat: implement login functionality"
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

*This README will evolve as the team finalizes its domain, problem statement, and project direction.*