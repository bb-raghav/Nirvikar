# GAT Hackathon – Global Academy of Technology

Welcome to our team's official repository for the **GAT Hackathon at Global Academy of Technology**.

This repository has been created as part of our pre-hackathon preparation. It will serve as our central workspace for collaboration, code management, documentation, and project development during the hackathon.

## Project Information

- **Event:** GAT Hackathon
- **Institution:** Global Academy of Technology
- **Team:** [Team Name]
- **Team Leader:** [Team Leader Name]
- **Project Name:** To be decided on the day of the hackathon.

The project idea, scope, technology stack, and implementation plan will be finalized once the hackathon problem statement is announced.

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
-