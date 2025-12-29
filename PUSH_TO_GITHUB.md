# How to Push to GitHub

## Initial Setup (if you don't have a GitHub repo yet)

1. **Create a new repository on GitHub**
   - Go to https://github.com/new
   - Name it something like `dynamic-theme` or `lumin-theme-engine`
   - Don't initialize with README, .gitignore, or license (we already have these)
   - Click "Create repository"

2. **Add the remote and push**

```bash
cd ~/Desktop/Lumin

# Add your GitHub repository as remote (replace YOUR_USERNAME and REPO_NAME)
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git

# Rename branch to 'main' (GitHub standard)
git branch -M main

# Push to GitHub
git push -u origin main
```

## If you already have a GitHub repo

```bash
cd ~/Desktop/Lumin

# Add remote (replace with your actual repo URL)
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git

# Push
git push -u origin main
```

## Future Updates

After making changes:

```bash
git add .
git commit -m "Description of changes"
git push
```

## What's Included

- All source code (Python modules)
- Documentation (README.md, KNOWN_ISSUES.md)
- Configuration files (.gitignore, requirements.txt, setup.py)
- Helper scripts (run.sh, test_terminal.py, Makefile)
- Service file template (dynamic-theme.service)

## What's NOT Included (via .gitignore)

- Virtual environment (.venv/)
- Python cache files (__pycache__/)
- User configuration (~/.config/dynamic-theme/config.json)
- IDE files (.vscode/, .idea/)
- OS files (.DS_Store, etc.)

