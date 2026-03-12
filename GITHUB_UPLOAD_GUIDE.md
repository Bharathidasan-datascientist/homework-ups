# GitHub Upload Guide

**Upload Your RAG Chatbot Project to Personal GitHub**

---

## ⚠️ IMPORTANT: Security First

Your `.env` file contains an API key that is now visible on your local system. Before uploading to GitHub, you need to:

1. ✅ Create a `.gitignore` file (prevents accidental commits)
2. ✅ Initialize git repository
3. ✅ Push to GitHub
4. ⚠️ **Regenerate your Groq API key** (for security)

---

## 📋 Prerequisites

Before starting, make sure you have:

- [ ] Git installed (`git --version` should work)
- [ ] GitHub account (create at https://github.com if needed)
- [ ] GitHub credentials set up (if using SSH keys or personal access token)

Check git is installed:
```bash
git --version
# Should show something like: git version 2.40.0
```

---

## 🚀 Step-by-Step Upload Guide

### Step 1: Create `.gitignore` File

This file tells git which files/folders to NEVER commit.

```bash
cd /Users/bhvg/homework-ups

# Create .gitignore file with necessary exclusions
cat > .gitignore << 'EOF'
# Virtual Environment
venv/
env/
*.venv

# Vector Database
chroma_db/

# Secrets & Environment
.env
.env.local
.env.*.local
*.key
*.pem

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
*.egg-info/
dist/
build/
.eggs/
*.egg

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Optional: Feedback logs (if you want to keep them private)
feedback_log.jsonl

# Optional: Document cache
*.pdf.cache
EOF

# Verify it was created
cat .gitignore
```

**Expected output** (shows all the patterns that will be ignored):
```
# Virtual Environment
venv/
...
```

---

### Step 2: Initialize Git Repository

```bash
cd /Users/bhvg/homework-ups

# Initialize git
git init

# Verify it was created
ls -la | grep git
# Should show: drwxr-xr-x  .git
```

---

### Step 3: Configure Git (if not already done)

Set your name and email for commits:

```bash
# Check if already configured
git config --global user.email

# If empty, configure it
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# Verify
git config --global user.name
git config --global user.email
```

---

### Step 4: Add Files to Git

```bash
cd /Users/bhvg/homework-ups

# Check what will be added (preview)
git status

# Add all files (except those in .gitignore)
git add .

# Verify what's staged
git status
# Should show all your source files, but NOT venv/, chroma_db/, or .env
```

**⚠️ IMPORTANT**: Check the output of `git status`. Make sure:
- ✅ All `.py` files are listed
- ✅ `README.md` and documentation files are listed
- ✅ `requirements.txt` is listed
- ❌ `venv/` is NOT listed
- ❌ `chroma_db/` is NOT listed
- ❌ `.env` is NOT listed

---

### Step 5: Create First Commit

```bash
cd /Users/bhvg/homework-ups

git commit -m "Initial commit: RAG Document Q&A System with retrieval quality innovations

- Hybrid search (semantic + BM25)
- Cross-encoder re-ranking
- Answer confidence scoring
- Query expansion
- Multi-document retrieval
- User feedback loop"
```

**Verify commit was successful**:
```bash
git log --oneline
# Should show your commit
```

---

### Step 6: Create GitHub Repository

1. Go to https://github.com/new
2. Fill in:
   - **Repository name**: `rag-document-qa` (or your preferred name)
   - **Description**: "AI-powered Q&A system for PDF documents with advanced retrieval innovations"
   - **Visibility**: Select "Public" (if you want to share) or "Private" (if personal)
   - **Initialize repository**: Leave unchecked (we already have files)
3. Click "Create repository"

**Copy the repository URL** - you'll need it next

---

### Step 7: Add Remote and Push

```bash
cd /Users/bhvg/homework-ups

# Add remote (replace URL with your repository URL)
git remote add origin https://github.com/YOUR_USERNAME/rag-document-qa.git

# Verify remote was added
git remote -v
# Should show your repository URL

# Push to GitHub (main/master branch)
git branch -M main
git push -u origin main

# Verify it worked
git log --oneline --graph
```

**Expected output** from push:
```
Enumerating objects: 42, done.
Counting objects: 100% (42/42), done.
Delta compression using up to 8 threads
Compressing objects: 100% (28/28), done.
Writing objects: 100% (42/42), 150 KB | 1.5 MB/s, done.
Total 42 (delta 8), reused 0 (delta 0), reused pack 0 (delta 0)
To https://github.com/YOUR_USERNAME/rag-document-qa.git
 * [new branch]      main -> main
Branch 'main' is set to tracking branch 'origin/main' from 'origin'.
```

---

### Step 8: Verify Upload

1. Go to your repository URL: `https://github.com/YOUR_USERNAME/rag-document-qa`
2. Verify all files are there:
   - ✅ `.gitignore` visible
   - ✅ `README.md` visible
   - ✅ All `.py` files visible
   - ❌ No `venv/` folder
   - ❌ No `.env` file (secrets protected!)

---

## 🔐 Step 9: Regenerate API Key (Security)

Since your API key was visible locally, regenerate it for security:

1. Go to https://console.groq.com/keys
2. Find your old API key and delete it
3. Click "Create API Key"
4. Copy the new key
5. Update your local `.env` file:
   ```bash
   echo "GROQ_API_KEY=gsk_YOUR_NEW_KEY_HERE" > /Users/bhvg/homework-ups/.env
   ```

**Verify new key works**:
```bash
source venv/bin/activate
streamlit run app.py
# App should start without API key errors
```

---

## 📝 Future Commits

After the initial upload, to make updates:

```bash
cd /Users/bhvg/homework-ups

# Make changes to files...

# Check what changed
git status

# Stage changes
git add .

# Commit with message
git commit -m "Your commit message"

# Push to GitHub
git push
```

---

## 🔄 Keeping Up with Updates

To update your local repo if you make changes on GitHub:

```bash
cd /Users/bhvg/homework-ups

# Fetch changes
git pull

# This downloads any changes made on GitHub
```

---

## ✅ Common Commands Reference

```bash
# Check status
git status

# See commit history
git log --oneline

# See branches
git branch -a

# See remote URLs
git remote -v

# Push changes
git push

# Pull changes
git pull

# Stash changes (temporary save)
git stash

# Undo last commit (keeps files)
git reset --soft HEAD~1

# Undo last commit (removes files)
git reset --hard HEAD~1
```

---

## 🆘 Troubleshooting

### "fatal: not a git repository"
```bash
# You're not in the right directory
cd /Users/bhvg/homework-ups
# Then run git commands
```

### "permission denied (publickey)"
```bash
# SSH key issue - use HTTPS instead
# Go to: https://github.com/settings/tokens
# Create personal access token
# Use token as password when prompted
```

### ".env file was committed"
```bash
# Remove it from git history
git rm --cached .env
git commit -m "Remove .env file from tracking"
git push

# Add to .gitignore if not already there
echo ".env" >> .gitignore
git add .gitignore
git commit -m "Add .env to gitignore"
git push
```

### "I committed secrets by accident"
```bash
# 1. Regenerate all API keys immediately
# 2. Remove the commit from history (git filter-branch)
# 3. Force push to GitHub (carefully)
# See: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository
```

---

## 🎉 You're Done!

Your RAG project is now on GitHub!

**Next steps**:
1. ✅ Regenerate API key (for security)
2. ✅ Update README with link to GitHub repo
3. ✅ Make future commits as you improve the project
4. ✅ Share the repo URL with others (if public)

---

## 📚 Helpful Links

- **GitHub Docs**: https://docs.github.com
- **Git Cheat Sheet**: https://git-scm.com/docs
- **GitHub CLI**: https://cli.github.com (alternative to web interface)
- **GitHub Desktop**: https://desktop.github.com (GUI alternative)

---

**Happy coding!** 🚀