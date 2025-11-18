# 🌳 Structure Check Feature - NEW!

## What is it?

A new validation step (Step 3) that displays the task directory structure in a tree format and validates it against the Terminal Bench standard structure.

## Where is it?

**New workflow order:**
1. 📤 Upload
2. ✅ Validator
3. **🌳 Structure Check** ← NEW!
4. 📋 task.yaml
5. 🔧 solution.sh
6. 🐳 Dockerfile
7. 🤖 LLM Consistency Check
8. 📊 Model Results
9. 🎯 Final Review

## What does it show?

### 1. **Visual Tree Structure**
Displays the complete directory tree of your uploaded task package in an expandable viewer:

```
tb-file-system-dedup-hash-hardlinks-report-hard/
├── Tasks/
│   ├── file-system/
│   │   └── 9999664b-b56d-44e6-b01b-879990247189-terminal-bench-dedup-hash-hardlinks-report-hard/
│   │       ├── Dockerfile
│   │       ├── docker-compose.yaml
│   │       ├── run-tests.sh
│   │       ├── solution.sh
│   │       ├── task.yaml
│   │       ├── tests/
│   │       │   └── test_outputs.py
│   │       └── model-run-logs/
│   │           ├── golden-solution-log/
│   │           ├── claude-sonnet-4-5-20250929/
│   │           └── qwen3-coder-480b-a35b-instruct/
│   └── sft-task/
│       └── terminal-bench-dedup-hash-hardlinks-report-hard-sft.ipynb
```

### 2. **Structure Validation**
Automatically checks for:

#### Critical Issues (❌ Errors):
- Missing `Tasks/` directory at root
- Missing domain directories under `Tasks/`
- Missing required files in task directories:
  - `Dockerfile`
  - `docker-compose.yaml`
  - `run-tests.sh`
  - `solution.sh`
  - `task.yaml`
- Missing `tests/` directory
- Missing `test_outputs.py` in tests directory

#### Warnings (⚠️):
- Missing `model-run-logs/` directory
- Missing `golden-solution-log/` directory
- Missing `Tasks/sft-task/` directory
- Missing SFT notebooks for specific difficulties

### 3. **Expected Structure Reference**
Shows the complete expected structure in a collapsible section for reference:
- Template with placeholders (`<domain>`, `<uuid>`, `<slug>`)
- All required files and directories
- Optional directories marked clearly
- SFT notebook requirements for each difficulty level

## How does validation work?

### File Structure Rules:
1. **Root Level**: Must contain `Tasks/` directory
2. **Domain Level**: `Tasks/<domain>/` (e.g., `file-system`, `application-development`)
3. **Task Level**: `<uuid>-terminal-bench-<slug>-<difficulty>/`
   - Difficulty: `easy`, `medium`, or `hard`
4. **Required Files** in each task directory
5. **Required Subdirectories**: `tests/` with `test_outputs.py`
6. **Model Logs**: `model-run-logs/` with at least `golden-solution-log/`

### SFT Notebook Validation:
- For each difficulty level found in the package, there must be a corresponding SFT notebook
- Located in `Tasks/sft-task/`
- Named: `terminal-bench-<slug>-<difficulty>-sft.ipynb`
- Example: If you have `hard` and `medium` task directories, you need:
  - `terminal-bench-<slug>-hard-sft.ipynb`
  - `terminal-bench-<slug>-medium-sft.ipynb`

## What you'll see:

### Success State:
```
✅ Structure validation passed! All required files and directories are present.
```
- Green success message
- Step automatically marked complete
- Can proceed to next step

### Error State:
```
**Found 3 critical issue(s):**
❌ Missing `Dockerfile` in `file-system/xxx-terminal-bench-task-hard/`
❌ Missing `tests/` directory in `file-system/xxx-terminal-bench-task-hard/`
❌ Missing `test_outputs.py` in `file-system/xxx-terminal-bench-task-hard/tests/`

**Found 2 warning(s):**
⚠️ Missing `model-run-logs/` in `file-system/xxx-terminal-bench-task-hard/`
⚠️ Missing SFT notebook for difficulty: hard in `Tasks/sft-task/`
```
- Red error messages for critical issues
- Yellow warning messages for non-critical issues
- Clear indication of what's missing and where

## Benefits:

✅ **Early Detection** - Catch structural issues before reviewing individual files  
✅ **Visual Clarity** - See the entire structure at a glance  
✅ **Specific Feedback** - Know exactly what's missing and where  
✅ **Standard Compliance** - Ensures packages follow Terminal Bench conventions  
✅ **SFT Validation** - Confirms all difficulty levels have corresponding notebooks  
✅ **Time Saving** - No need to manually check each directory  

## When to use it?

**Always!** This step should be run for every task package to ensure:
- Standard directory structure is followed
- All required files are present
- SFT notebooks exist for all difficulties
- No critical files are missing

## Tips:

💡 **Fix errors before proceeding** - While you can skip this step, it's recommended to fix structural issues first

💡 **Check the tree view** - Even if validation passes, review the tree to understand the package structure

💡 **Compare with expected structure** - Use the "View Expected Structure" dropdown to see what's required

💡 **Warnings are okay** - Warnings (⚠️) are non-critical and may be acceptable depending on the task

---

This feature ensures your Terminal Bench tasks are properly structured before you dive into detailed file reviews! 🚀

