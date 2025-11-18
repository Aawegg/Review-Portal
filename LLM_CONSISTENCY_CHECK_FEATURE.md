# 🤖 LLM Consistency Check - NEW FEATURE

## What is it?

A new validation step (Step 6) that generates a comprehensive prompt for checking consistency between `task.yaml`, `solution.sh`, and `test_outputs.py`.

## Where is it?

**New workflow order:**
1. 📤 Upload
2. ✅ Validator
3. 📋 task.yaml
4. 🔧 solution.sh
5. 🐳 Dockerfile
6. **🤖 LLM Consistency Check** ← NEW!
7. 📊 Model Results
8. 🎯 Final Review

## What does it check?

The generated prompt asks an LLM to analyze for:

### 1. **Hardcoded Values**
- Solution using hardcoded answers instead of computing them
- Magic numbers that are dataset-specific
- Pre-computed results or placeholders

### 2. **Cheating & Malpractice**
- Solutions exploiting test implementation details
- Dataset-specific conditional branches
- Tests importing or running solution code (forbidden)
- Circular dependencies

### 3. **Consistency Issues**
- Requirements in task.yaml not covered by tests
- Tests checking things not mentioned in task.yaml
- Solution not implementing all task.yaml requirements
- Inconsistent input/output paths

### 4. **Test Quality**
- Clear and specific assertions
- Edge case coverage
- Deterministic tests (no random/timing issues)
- Both format AND correctness validation

### 5. **Red Flags**
- Overly simple tests for complex requirements
- Suspiciously short solutions
- Tests only checking file existence, not contents
- Missing validation for critical requirements

## How to use it?

### Step 1: Navigate to the step
After reviewing the Dockerfile, click **"Next: LLM Check →"**

### Step 2: Review the generated prompt
The portal will display a comprehensive prompt containing:
- Full `task.yaml` content
- Full `solution.sh` content
- Full `test_outputs.py` content
- Detailed analysis checklist
- Required output format

### Step 3: Copy the prompt
Click anywhere in the code block and press Ctrl+A (or Cmd+A) to select all, then Ctrl+C (or Cmd+C) to copy.

### Step 4: Paste into any LLM
- **Claude** (claude.ai)
- **ChatGPT** (chat.openai.com)
- **Gemini** (gemini.google.com)
- **Any other LLM**

### Step 5: Get the analysis
The LLM will provide:
- **Consistency Score: X/10**
- **Summary (5-7 lines)** - concise overview
- **Detailed Findings** - for each category
- **Recommendations** - actionable improvements

### Step 6: Continue or take action
- Click **"✅ Mark Complete"** to proceed
- Or **"⏭️ Skip & Continue"** if you want to skip this check
- Or **"🔙 Previous Step"** to go back

## Example Output Format

```
CONSISTENCY SCORE: 9/10

SUMMARY (5-7 lines):
The task shows strong consistency across all three files. The task.yaml clearly 
defines requirements for file system deduplication with specific metrics. The 
solution.sh implements a genuine algorithm without hardcoded values, computing 
all outputs dynamically. Tests comprehensively validate all requirements including 
edge cases like hard links and symlinks. No cheating patterns detected. Minor 
improvement: could add more permission error edge case tests.

DETAILED FINDINGS:

1. **Hardcoded Values:** None found. Solution computes all values dynamically...
2. **Cheating/Malpractice:** No red flags. Tests correctly validate outputs...
3. **Consistency Issues:** All task.yaml requirements have corresponding tests...
4. **Test Quality:** Excellent test coverage with clear assertions...
5. **Recommendations:** Consider adding tests for permission errors...
```

## Benefits

✅ **Catches hidden issues** - Finds problems manual review might miss
✅ **No setup required** - Just copy and paste into any LLM
✅ **Comprehensive** - Checks 5 major categories of potential issues
✅ **Fast** - Get detailed analysis in seconds
✅ **Flexible** - Use any LLM you prefer
✅ **Documented** - Get a written record for your review

## When to use it?

- **Always**: For every task before final approval
- **Especially** when:
  - Solution seems suspiciously simple
  - Tests seem too easy
  - You're unsure about consistency
  - Task is complex with many requirements
  - You want a second opinion

## Tips

💡 **Save the LLM output**: Copy the LLM's response and paste it in the "Final Review" step notes

💡 **Use multiple LLMs**: Try Claude, GPT-4, and Gemini for different perspectives

💡 **Focus on the summary**: The 5-7 line summary usually catches the most critical issues

💡 **Check recommendations**: Even high-scoring tasks often have useful improvement suggestions

---

This feature ensures your Terminal Bench tasks are high-quality, fair, and free from cheating! 🎯

