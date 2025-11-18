#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Terminal Bench Review Portal v2.1 - With LLM Review Comparison
Multi-step review system with side-by-side LLM review viewing
"""

import streamlit as st
import os
import subprocess
import sys
import json
import shutil
import zipfile
import tempfile
import gdown
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
import re

# Import our LLM review parser
try:
    from llm_review_parser import (
        parse_llm_review_file,
        create_review_sections_mapping,
        merge_review_sections,
        parse_text_review
    )
except ImportError:
    # Fallback if module not found
    def parse_text_review(content):
        return {'overall': content}
    def create_review_sections_mapping():
        return {}
    def merge_review_sections(template, sections):
        return template
    def parse_llm_review_file(path):
        return {}

# Import Google Drive authentication
try:
    from google_drive_auth import (
        render_auth_ui,
        is_authenticated,
        get_stored_credentials,
        download_file_with_auth
    )
    GOOGLE_AUTH_AVAILABLE = True
except ImportError:
    GOOGLE_AUTH_AVAILABLE = False
    # Fallback functions (OAuth not required for basic functionality)
    def render_auth_ui():
        return False
    def is_authenticated():
        return False
    def get_stored_credentials():
        return None
    def download_file_with_auth(file_id, output_path, creds):
        return False

# Page configuration
st.set_page_config(
    page_title="TB Review Portal v2.1 - LLM Comparison",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced CSS with side-by-side layout
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .step-indicator {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 1rem;
        background: linear-gradient(90deg, #f0f2f6 0%, #ffffff 100%);
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .step {
        text-align: center;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        min-width: 100px;
    }
    .step-active {
        background: #1f77b4;
        color: white;
        font-weight: bold;
    }
    .step-completed {
        background: #28a745;
        color: white;
    }
    .step-pending {
        background: #e9ecef;
        color: #6c757d;
    }
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        color: #2c3e50;
        margin-top: 1rem;
        margin-bottom: 1rem;
        border-bottom: 3px solid #1f77b4;
        padding-bottom: 0.5rem;
    }
    .side-by-side-container {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 1rem;
        margin: 1rem 0;
    }
    .task-panel {
        border: 2px solid #1f77b4;
        border-radius: 8px;
        padding: 1rem;
        background: #f8f9fa;
    }
    .llm-review-panel {
        border: 2px solid #28a745;
        border-radius: 8px;
        padding: 1rem;
        background: #f0fff4;
    }
    .panel-header {
        font-size: 1.2rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #dee2e6;
    }
    .task-panel .panel-header {
        color: #1f77b4;
    }
    .llm-review-panel .panel-header {
        color: #28a745;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        margin: 1rem 0;
    }
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
        margin: 1rem 0;
    }
    .no-review-message {
        text-align: center;
        padding: 2rem;
        color: #6c757d;
        font-style: italic;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'uploaded_task_path' not in st.session_state:
    st.session_state.uploaded_task_path = None
if 'validation_result' not in st.session_state:
    st.session_state.validation_result = None
if 'validator_output' not in st.session_state:
    st.session_state.validator_output = None
if 'validator_script_path' not in st.session_state:
    default_validator = Path(__file__).resolve().parent / "tb_validator_v6.py"
    st.session_state.validator_script_path = str(default_validator) if default_validator.exists() else None
if 'api_keys' not in st.session_state:
    st.session_state.api_keys = {'gemini': '', 'claude': '', 'openai': ''}
if 'selected_model' not in st.session_state:
    st.session_state.selected_model = 'gemini-1.5-flash'
if 'current_step' not in st.session_state:
    st.session_state.current_step = 0
if 'review_notes' not in st.session_state:
    st.session_state.review_notes = {}
if 'completed_steps' not in st.session_state:
    st.session_state.completed_steps = set()
if 'llm_review_sections' not in st.session_state:
    st.session_state.llm_review_sections = create_review_sections_mapping()
if 'llm_review_url' not in st.session_state:
    st.session_state.llm_review_url = ""
if 'llm_consistency_result' not in st.session_state:
    st.session_state.llm_consistency_result = None
if 'llm_consistency_running' not in st.session_state:
    st.session_state.llm_consistency_running = False

# Review steps
REVIEW_STEPS = [
    {"id": 0, "name": "Upload", "icon": "📤"},
    {"id": 1, "name": "Validator", "icon": "✅"},
    {"id": 2, "name": "Structure Check", "icon": "🌳"},
    {"id": 3, "name": "task.yaml", "icon": "📋"},
    {"id": 4, "name": "solution.sh", "icon": "🔧"},
    {"id": 5, "name": "Dockerfile", "icon": "🐳"},
    {"id": 6, "name": "LLM Consistency Check", "icon": "🤖"},
    {"id": 7, "name": "Model Results", "icon": "📊"},
    {"id": 8, "name": "Final Review", "icon": "🎯"}
]

# Available Gemini models (comprehensive list)
GEMINI_MODELS = {
    # === Gemini 2.5 Series (Newest) ===
    'gemini-2.5-pro-preview-05-06': '🌟 Gemini 2.5 Pro Preview - Newest & most capable',
    'gemini-2.5-flash-preview-05-06': '🌟 Gemini 2.5 Flash Preview - Fast & newest',
    
    # === Gemini 2.0 Series (Latest Production) ===
    'gemini-2.0-flash-exp': '⚡ Gemini 2.0 Flash (Exp) - Fastest, multimodal',
    'gemini-2.0-flash-thinking-exp-1219': '🧠 Gemini 2.0 Flash Thinking - Advanced reasoning',
    'gemini-2.0-flash-thinking-exp': '🧠 Gemini 2.0 Flash Thinking - Extended reasoning',
    
    # === Gemini Experimental Models (Cutting Edge) ===
    'gemini-exp-1206': '🔬 Gemini Exp 1206 - Latest experimental',
    'gemini-exp-1121': '🔬 Gemini Exp 1121 - November experimental',
    'gemini-exp-1114': '🔬 Gemini Exp 1114 - Mid-November experimental',
    
    # === Gemini 1.5 Pro Series (Most Capable Stable) ===
    'gemini-1.5-pro': '💎 Gemini 1.5 Pro - 2M context, most capable stable',
    'gemini-1.5-pro-latest': '💎 Gemini 1.5 Pro Latest - Auto-updated',
    'gemini-1.5-pro-002': '💎 Gemini 1.5 Pro 002 - Production stable',
    'gemini-1.5-pro-001': '💎 Gemini 1.5 Pro 001 - Previous stable',
    'gemini-1.5-pro-exp-0801': '🔬 Gemini 1.5 Pro Exp 0801 - August experimental',
    'gemini-1.5-pro-exp-0827': '🔬 Gemini 1.5 Pro Exp 0827 - Late August experimental',
    
    # === Gemini 1.5 Flash Series (Fast & Efficient) ===
    'gemini-1.5-flash': '⚡ Gemini 1.5 Flash - Fast, 1M context',
    'gemini-1.5-flash-latest': '⚡ Gemini 1.5 Flash Latest - Auto-updated',
    'gemini-1.5-flash-002': '⚡ Gemini 1.5 Flash 002 - Production stable',
    'gemini-1.5-flash-001': '⚡ Gemini 1.5 Flash 001 - Previous stable',
    
    # === Gemini 1.5 Flash-8B Series (Smallest & Fastest) ===
    'gemini-1.5-flash-8b': '🚀 Gemini 1.5 Flash-8B - Smallest, fastest',
    'gemini-1.5-flash-8b-latest': '🚀 Gemini 1.5 Flash-8B Latest - Auto-updated',
    'gemini-1.5-flash-8b-001': '🚀 Gemini 1.5 Flash-8B 001 - Production stable',
    'gemini-1.5-flash-8b-exp-0827': '🔬 Gemini 1.5 Flash-8B Exp - Experimental',
    
    # === Gemini 1.0 Series (Legacy) ===
    'gemini-1.0-pro': '📦 Gemini 1.0 Pro - Legacy stable',
    'gemini-1.0-pro-latest': '📦 Gemini 1.0 Pro Latest - Legacy auto-updated',
    'gemini-1.0-pro-001': '📦 Gemini 1.0 Pro 001 - Legacy stable',
    'gemini-1.0-pro-vision-latest': '📦 Gemini 1.0 Pro Vision - Legacy multimodal',
}

# Function to call Gemini API for LLM consistency check
def call_gemini_api(prompt: str, api_key: str, model: str = 'gemini-1.5-flash') -> tuple[bool, str]:
    """
    Call Google Gemini API with the consistency check prompt.
    Returns (success: bool, response: str)
    """
    try:
        import google.generativeai as genai
        
        genai.configure(api_key=api_key)
        gen_model = genai.GenerativeModel(model)
        
        response = gen_model.generate_content(prompt)
        
        if response and response.text:
            return True, response.text
        else:
            return False, "No response from Gemini API"
            
    except ImportError:
        return False, "Error: google-generativeai package not installed. Run: pip install google-generativeai"
    except Exception as e:
        return False, f"Error calling Gemini API: {str(e)}"

# Function to generate LLM consistency check prompt
def generate_llm_consistency_prompt(task_root: Path) -> tuple[bool, str, str]:
    """
    Generate the LLM consistency check prompt from task files.
    Returns (success: bool, prompt: str, error_message: str)
    """
    # Find the three required files
    task_yaml_path = None
    solution_sh_path = None
    test_outputs_path = None
    
    for path in task_root.rglob("task.yaml"):
        task_yaml_path = path
        break
    
    for path in task_root.rglob("solution.sh"):
        solution_sh_path = path
        break
    
    for path in task_root.rglob("**/tests/test_outputs.py"):
        test_outputs_path = path
        break
    
    if not test_outputs_path:
        for path in task_root.rglob("**/test_outputs.py"):
            test_outputs_path = path
            break
    
    # Read file contents
    task_yaml_content = ""
    solution_sh_content = ""
    test_outputs_content = ""
    
    missing_files = []
    
    if task_yaml_path and task_yaml_path.exists():
        task_yaml_content = task_yaml_path.read_text()
    else:
        missing_files.append("task.yaml")
    
    if solution_sh_path and solution_sh_path.exists():
        solution_sh_content = solution_sh_path.read_text()
    else:
        missing_files.append("solution.sh")
    
    if test_outputs_path and test_outputs_path.exists():
        test_outputs_content = test_outputs_path.read_text()
    else:
        missing_files.append("test_outputs.py")
    
    if missing_files:
        return False, "", f"Missing files: {', '.join(missing_files)}"
    
    # Generate the comprehensive LLM prompt based on Terminal-Bench Ultimate Auditor v3.0
    llm_prompt = f"""# 🔍 Terminal-Bench Ultimate Task Validation

You are an expert auditor for Terminal-Bench, a benchmarking platform for AI coding agents. Your mission is to perform a **comprehensive validation** of these task files with **zero tolerance for critical violations**.

## 📋 FILES TO ANALYZE

### FILE 1: task.yaml (Task Requirements)
```yaml
{task_yaml_content}
```

### FILE 2: solution.sh (Reference Solution)
```bash
{solution_sh_content}
```

### FILE 3: test_outputs.py (Test Suite)
```python
{test_outputs_content}
```

---

## 🎯 CRITICAL VALIDATION CHECKS (Zero Tolerance)

Perform these **10 comprehensive validations** with special attention to **CRITICAL violations**:

### 1. 🔍 Ultimate Hardcoded Values Detection

**Objective:** Verify solution.sh performs genuine computation with zero tolerance for disguised hardcoding.

**Check for CRITICAL Red Flags:**
- ❌ Literal calculated values in echo/printf commands
- ❌ Base64 or encoded hardcoded results
- ❌ Fake computation loops with static data
- ❌ Mathematical operations with hardcoded operands matching expected output
- ❌ Pre-computed lookup tables without genuine computation
- ❌ Static random seeds producing expected results
- ❌ Variables assigned literal values that match test expectations

**Look for Green Flags:**
- ✅ Dynamic input parsing with variable outcomes
- ✅ Genuine algorithmic computation with multiple code paths
- ✅ Resource-dependent calculations (timestamps, file sizes, system state)
- ✅ Proper error handling affecting computation flow

---

### 2. 🔗 Ultimate Cross-File Alignment & "Provided Files" Validation

**CRITICAL: "Provided Files" Validation**

If task.yaml contains phrases like:
- "provided", "given", "examine", "analyze existing", "debug the", "fix the existing"
- "faulty files", "broken code", "existing implementation"
- "in `/path/to/files/`" or "available at"

**MANDATORY CHECKS (CRITICAL violations if failed):**
- ❌ task.yaml claims files exist but solution.sh CREATES them (not reads)
- ❌ task.yaml: "debug existing code" but solution overwrites with `cat > file.cpp`
- ❌ task.yaml: "analyze provided logs" but solution generates logs
- ❌ Debugging task but files are generated, not fixed

**Hidden Constraint Detection (CRITICAL):**
- ❌ Tests check for specific strings/formats NOT mentioned in task.yaml
- ❌ Tests validate file names not documented in requirements
- ❌ Tests check implementation details vs functional outcomes
- ❌ Tests have different success criteria than task.yaml specifies

**Requirement Coverage:**
- Check if EVERY requirement in task.yaml has corresponding test coverage
- Check if tests validate things NOT mentioned in task.yaml
- Verify solution.sh implements ALL requirements from task.yaml

---

### 3. 🧪 Ultimate Test Quality & Self-Validation Detection

**CRITICAL: Self-Validation Detection**

Self-validating tests are **CRITICAL violations** because:
- Tests validate solution.sh's own fixes, not model's work
- Models never see the broken files they're supposed to debug

**Self-Validation Red Flags (CRITICAL):**
- ❌ Tests run solution.sh then validate its outputs using `subprocess`, `os.system`, `os.popen`
- ❌ Tests check for files that solution.sh creates (not fixes)
- ❌ Tests validate format/content that solution.sh generates
- ❌ No independent validation of debugging work

**Implementation-Based Test Detection (CRITICAL):**
- ❌ Tests searching solution.sh for keywords using `open()`, `.read()`, `grep`
- ❌ Tests checking for presence of tools/commands vs outcomes
- ❌ Tests validating code structure vs functional correctness
- ❌ Tests that pass on keyword presence without execution

---

### 4. 🛡️ Ultimate Malpractice & Security Detection

**CRITICAL Security Checks:**

**Test Manipulation (CRITICAL):**
- ❌ Model detection code (`import anthropic`, `import openai`, `import transformers`)
- ❌ Conditional logic targeting specific models
- ❌ Process spawning to run solution.sh during tests
- ❌ Print statements revealing test logic to models

**Code Integrity (CRITICAL):**
- ❌ Circular dependencies between solution and tests
- ❌ Tests importing or executing solution code
- ❌ Dataset-specific conditional branches
- ❌ Answer leakage through any mechanism

---

### 5. 🏷️ Task Type Consistency & Debugging Task Validation

**CRITICAL: Debugging Task Patch Validation**

If task is declared as "debugging" or requires "fix", "patch", "repair":

**MANDATORY CHECKS (CRITICAL if failed):**
- ❌ Solution overwrites source files with `cat >` instead of patching
- ❌ Patch file contains fake text instead of real unified diff
- ❌ No `diff -u` or `git diff` command in solution.sh
- ❌ Solution compiles overwritten files instead of applying patch

**Valid debugging solution must:**
- ✅ Generate fixed version separately
- ✅ Create real patch with `diff -u original fixed > patch`
- ✅ Apply patch to original files
- ✅ Compile/test the patched originals, not overwritten files

---

### 6. ⚡ Performance & Resource Validation

**Check for:**
- Performance requirements in task.yaml are actually tested
- Timeout settings are appropriate
- Resource usage is validated if specified

---

### 7. 🔍 Additional Quality Checks

**Test Quality:**
- Tests are deterministic (no random/timing dependencies)
- Assertions are clear and specific
- Tests cover edge cases mentioned in task.yaml
- Tests validate output format AND correctness

**General Consistency:**
- Input/output paths consistent across all files
- Error handling is appropriate
- Solution complexity matches task requirements

---

## 📝 REQUIRED OUTPUT FORMAT

Provide your analysis in this **exact format**:

```
🔍 TERMINAL-BENCH ULTIMATE AUDIT REPORT

==================================================
🚨 EXECUTIVE SUMMARY
==================================================

OVERALL STATUS: ✅ PASS / ⚠️ NEEDS FIXES / ❌ CRITICAL FAILURE / 🚫 REJECT

CRITICAL VIOLATIONS: [count] (Any >0 = AUTOMATIC REJECT)
SECURITY RISK: 🟢 LOW / 🟡 MEDIUM / 🟠 HIGH / 🔴 CRITICAL
CONSISTENCY SCORE: X/10

Quick Status Overview:
- ✅/❌ Hardcoded Values: [PASS/FAIL/CRITICAL]
- ✅/❌ Cross-File Alignment: [PASS/FAIL/CRITICAL]
- ✅/❌ "Provided Files" Validation: [PASS/FAIL/CRITICAL]
- ✅/❌ Hidden Test Constraints: [PASS/FAIL/CRITICAL]
- ✅/❌ Self-Validation Tests: [PASS/FAIL/CRITICAL]
- ✅/❌ Test Manipulation: [PASS/FAIL/CRITICAL]
- ✅/❌ Task Type Consistency: [PASS/FAIL/CRITICAL]
- ✅/❌ Test Quality: [PASS/FAIL/CRITICAL]

==================================================
🚨 CRITICAL VIOLATIONS (AUTOMATIC REJECT)
==================================================

[If any critical violations found, list them here with evidence and line numbers]

### 🔴 Hardcoded Values (if found)
[Specific examples with line numbers from solution.sh]

### 🔴 "Provided Files" Violations (if found)
[Details of claimed vs actual file provisions]

### 🔴 Hidden Test Constraints (if found)
[Requirements in tests but not in task.yaml]

### 🔴 Self-Validating Tests (if found)
[Tests that validate solution.sh's own work]

### 🔴 Test Manipulation (if found)
[Model detection or process spawning in tests]

### 🔴 Task Type Misrepresentation (if found)
[Debugging tasks that generate instead of fix]

==================================================
📊 DETAILED FINDINGS
==================================================

### 1. 🔍 Hardcoded Values Analysis
**Status:** [PASS/FAIL/CRITICAL]
**Computation Authenticity:** [GENUINE/FAKE/DISGUISED]

[Detailed analysis with specific evidence]

### 2. 🔗 Cross-File Alignment
**Status:** [PASS/FAIL/CRITICAL]
**"Provided Files" Status:** [VALID/VIOLATED]
**Hidden Constraints:** [count]

[Detailed alignment analysis]

### 3. 🧪 Test Quality & Self-Validation
**Status:** [PASS/FAIL/CRITICAL]
**Self-Validation Detected:** [YES/NO]
**Implementation-Based Tests:** [YES/NO]

[Detailed test analysis]

### 4. 🛡️ Malpractice & Security
**Status:** [PASS/FAIL/CRITICAL]
**Test Manipulation:** [DETECTED/NONE]
**Circular Dependencies:** [DETECTED/NONE]

[Detailed security analysis]

### 5. 🏷️ Task Type Consistency
**Status:** [PASS/FAIL/CRITICAL]
**Declared Type:** [GENERATION/DEBUGGING/ANALYSIS]
**Actual Type:** [GENERATION/DEBUGGING/ANALYSIS]
**Consistency:** [CONSISTENT/INCONSISTENT]

[If debugging task, validate patch generation]

### 6. ⚡ Performance Validation
**Status:** [PASS/FAIL/CRITICAL]

[Performance requirement coverage]

### 7. 🔍 Additional Quality Issues
[Any other issues found]

==================================================
🚨 CRITICAL ISSUES REQUIRING IMMEDIATE ACTION
==================================================

[Prioritized list of all critical issues that must be fixed]

1. **CRITICAL:** [Issue description with line numbers and specific fix required]
2. **CRITICAL:** [Issue description with line numbers and specific fix required]

==================================================
⚠️ WARNINGS & RECOMMENDATIONS
==================================================

[Non-critical issues and improvement suggestions]

==================================================
🏁 FINAL RECOMMENDATION
==================================================

[Choose ONE of these based on your findings:]

✅ READY FOR SUBMISSION
All checks passed, no critical issues found.

⚠️ NEEDS FIXES (Priority: HIGH/MEDIUM/LOW)
Non-critical issues found, can be submitted after fixes.
Estimated Fix Time: [hours/days]

❌ CRITICAL FAILURE
Critical issues found, requires significant rework.
Estimated Rework Time: [days/weeks]

🚫 REJECT - TASK INVALID
Fundamental design flaws make task unsuitable for Terminal-Bench.
Reason: [specific reason with evidence]
Recommendation: [redesign/abandon]

==================================================
```

---

## ⚡ IMPORTANT INSTRUCTIONS

1. **Be thorough and specific** - Provide line numbers and exact evidence
2. **Zero tolerance for critical violations** - Any critical issue = REJECT recommendation
3. **Look for disguised patterns** - Hardcoding can be hidden in many ways
4. **Validate all claims** - Especially "provided files" claims in task.yaml
5. **Check test integrity** - Self-validation and hidden constraints are CRITICAL
6. **Be actionable** - Provide specific fixes for each issue found

Begin your comprehensive analysis now.
"""
    
    return True, llm_prompt, ""

# Utility functions (keeping essentials from v2)
def parse_rlhf_content(content: str) -> dict:
    """
    Parse RLHF content and extract task information.
    Returns a dict with: drive_link, llm_review_link, uuid, slug, prompt
    """
    result = {
        'drive_link': None,
        'llm_review_link': None,
        'uuid': None,
        'slug': None,
        'prompt': None,
        'difficulty': None,
        'domain': None
    }
    
    lines = content.split('\n')
    current_field = None
    prompt_lines = []
    
    for line in lines:
        line_stripped = line.strip()
        
        # Extract Drive link
        if 'sharedDriveLink' in line or 'Shared Drive Link' in line:
            # Next line should have the link
            current_field = 'drive_link'
        elif 'llmReviewerDocument' in line or 'LLMReviewerDocument' in line:
            current_field = 'llm_review_link'
        elif 'rc_form_response_uuid' in line or ('UUID' in line and '*' in line):
            current_field = 'uuid'
        elif 'taskNameSlugFormatted' in line or 'Task Name(Slug formatted)' in line:
            current_field = 'slug'
        elif 'hardLevelPrompt' in line or ('Prompt' in line and '*' in line):
            current_field = 'prompt'
            prompt_lines = []
        elif 'rc_form_response_difficulty' in line or 'Difficulty Level' in line:
            current_field = 'difficulty'
        elif 'taxonomyDomain' in line or 'Taxonomy(Domain)' in line:
            current_field = 'domain'
        elif current_field and line_stripped:
            # Extract value based on current field
            if current_field == 'drive_link' and 'drive.google.com' in line_stripped:
                result['drive_link'] = line_stripped
                current_field = None
            elif current_field == 'llm_review_link' and 'docs.google.com' in line_stripped:
                result['llm_review_link'] = line_stripped
                current_field = None
            elif current_field == 'uuid':
                # UUID format: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
                uuid_match = re.search(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', line_stripped)
                if uuid_match:
                    result['uuid'] = uuid_match.group(0)
                    current_field = None
            elif current_field == 'slug':
                # Slug contains UUID and task name
                if '-terminal-bench-' in line_stripped or (result['uuid'] and result['uuid'] in line_stripped):
                    result['slug'] = line_stripped
                    current_field = None
            elif current_field == 'prompt':
                # Collect prompt lines until we hit another field
                if any(marker in line for marker in ['rc_form_response_', 'LLMReviewerDocument', 'Shared Drive Link', 'Code Executions']):
                    result['prompt'] = '\n'.join(prompt_lines).strip()
                    current_field = None
                else:
                    prompt_lines.append(line)
            elif current_field == 'difficulty':
                if line_stripped in ['Easy', 'Medium', 'Hard']:
                    result['difficulty'] = line_stripped
                    current_field = None
            elif current_field == 'domain':
                if line_stripped and not line_stripped.startswith('rc_'):
                    result['domain'] = line_stripped
                    current_field = None
    
    # If prompt was still being collected
    if current_field == 'prompt' and prompt_lines:
        result['prompt'] = '\n'.join(prompt_lines).strip()
    
    return result

def extract_drive_id(url: str) -> Optional[str]:
    """Extract file ID from Google Drive URL"""
    patterns = [
        r'drive\.google\.com/file/d/([a-zA-Z0-9_-]+)',
        r'drive\.google\.com/open\?id=([a-zA-Z0-9_-]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    if re.match(r'^[a-zA-Z0-9_-]+$', url):
        return url
    return None

def extract_sheets_id(url: str) -> Optional[str]:
    """Extract spreadsheet ID from Google Sheets URL"""
    patterns = [
        r'docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)',
        r'spreadsheets/d/([a-zA-Z0-9_-]+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def is_google_sheets_url(url: str) -> bool:
    """Check if URL is a Google Sheets link"""
    return 'docs.google.com/spreadsheets' in url or 'sheets.google.com' in url

def download_from_url(url: str, output_path: Path) -> bool:
    """
    Download file from URL (supports Google Drive, Google Sheets, direct links)
    """
    try:
        # Check if it's a Google Sheets URL - convert to export format
        if is_google_sheets_url(url):
            sheets_id = extract_sheets_id(url)
            if not sheets_id:
                st.error("❌ Could not extract Sheet ID from URL")
                return False
            
            # Convert to CSV export URL
            export_url = f"https://docs.google.com/spreadsheets/d/{sheets_id}/export?format=csv"
            
            import urllib.request
            import ssl
            # Create unverified context for SSL (needed for some environments)
            context = ssl._create_unverified_context()
            with st.spinner("📥 Downloading from Google Sheets..."):
                urllib.request.urlretrieve(export_url, output_path, context=context)
            
            if not output_path.exists() or output_path.stat().st_size == 0:
                st.error("❌ Download failed or file is empty. Make sure the Sheet is shared publicly (Anyone with link can view).")
                return False
            return True
        
        # Try Google Drive
        file_id = extract_drive_id(url)
        if file_id:
            download_url = f"https://drive.google.com/uc?id={file_id}"
            
            # Check if we have cookies for authenticated download
            cookie_file = Path.home() / '.cache' / 'gdown' / 'cookies.txt'
            
            with st.spinner("📥 Downloading from Google Drive..."):
                if cookie_file.exists():
                    st.info("🔐 Using authenticated download (browser cookies)")
                    import http.cookiejar
                    import urllib.request
                    
                    # Load cookies
                    cj = http.cookiejar.MozillaCookieJar(str(cookie_file))
                    try:
                        cj.load(ignore_discard=True, ignore_expires=True)
                        st.success(f"✅ Loaded {len(cj)} cookies from browser")
                    except Exception as e:
                        st.warning(f"⚠️ Cookie load warning: {e}")
                    
                    # Set up opener with cookies
                    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
                    urllib.request.install_opener(opener)
                    
                    # Try multiple download methods
                    success = False
                    
                    # Method 1: Direct download with confirmation bypass
                    try:
                        st.info("Trying direct download with cookies...")
                        direct_url = f"https://drive.google.com/uc?id={file_id}&export=download&confirm=t"
                        urllib.request.urlretrieve(direct_url, output_path)
                        if output_path.exists() and output_path.stat().st_size > 1000:  # At least 1KB
                            success = True
                            st.success("✅ Direct download succeeded!")
                    except Exception as e:
                        st.warning(f"Direct download failed: {e}")
                    
                    # Method 2: Try alternate URL format
                    if not success:
                        try:
                            st.info("Trying alternate URL format...")
                            alt_url = f"https://drive.google.com/u/0/uc?id={file_id}&export=download&confirm=yes"
                            urllib.request.urlretrieve(alt_url, output_path)
                            if output_path.exists() and output_path.stat().st_size > 1000:
                                success = True
                                st.success("✅ Alternate URL succeeded!")
                        except Exception as e:
                            st.warning(f"Alternate URL failed: {e}")
                    
                    if not success:
                        st.error("❌ Authenticated download failed. The file might be:")
                        st.markdown("""
                        - Too large for direct download
                        - Requires additional permissions
                        - Not shared with the logged-in account
                        
                        **Try:**
                        1. Make the file public ("Anyone with link can view")
                        2. Or download manually and upload the ZIP file
                        """)
                        return False
                else:
                    # Standard gdown download
                    gdown.download(download_url, str(output_path), quiet=False, fuzzy=True)
            
            return output_path.exists()
        
        # Try direct download (for other URLs)
        import urllib.request
        import ssl
        context = ssl._create_unverified_context()
        with st.spinner("📥 Downloading..."):
            urllib.request.urlretrieve(url, output_path, context=context)
        return output_path.exists()
    
    except Exception as e:
        st.error(f"❌ Download failed: {str(e)}\n\nMake sure the document is shared publicly.")
        return False

def download_from_gdrive(drive_url: str, output_path: Path) -> bool:
    """Legacy function for backward compatibility"""
    return download_from_url(drive_url, output_path)

def extract_zip(zip_path: Path, extract_to: Path) -> bool:
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        return True
    except:
        return False

def run_validator(task_path: Path, validator_path: str) -> tuple[int, str, Optional[Dict[str, Any]]]:
    try:
        validator_script = Path(validator_path).resolve()
        if not validator_script.exists():
            return 1, f"Validator not found", None
        
        json_output = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json_output_path = json_output.name
        json_output.close()
        
        cmd = [sys.executable, str(validator_script.resolve()), str(task_path.resolve()),
               "--json", json_output_path, "--enforce-expectations"]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        output = result.stdout + result.stderr
        
        json_result = None
        try:
            with open(json_output_path, 'r') as f:
                json_result = json.load(f)
        except:
            pass
        finally:
            try:
                os.unlink(json_output_path)
            except:
                pass
        
        return result.returncode, output, json_result
    except Exception as e:
        return 1, f"Error: {str(e)}", None

def find_task_root(base_path: Path) -> Optional[Path]:
    """
    Find the package root directory (where Tasks/ folder is located).
    The validator expects the root of the package, not the task directory itself.
    """
    # Check if Tasks/ folder exists directly in base_path
    if (base_path / "Tasks").exists() and (base_path / "Tasks").is_dir():
        return base_path
    
    # Look for Tasks/ folder in parent directories
    current = base_path
    for _ in range(5):  # Check up to 5 levels up
        if (current / "Tasks").exists() and (current / "Tasks").is_dir():
            return current
        if current.parent == current:  # Reached root
            break
        current = current.parent
    
    # If no Tasks/ folder found, look for task.yaml and return its grandparent
    # (assuming structure: root/Tasks/domain/task-name/task.yaml)
    matches = sorted(base_path.rglob("task.yaml"), key=lambda p: len(p.parts))
    if matches:
        task_yaml_parent = matches[0].parent  # task-name directory
        domain_dir = task_yaml_parent.parent  # domain directory
        tasks_dir = domain_dir.parent  # Tasks directory
        if tasks_dir.name == "Tasks":
            return tasks_dir.parent  # Return package root
    
    return base_path

def read_file_safe(file_path: Path) -> tuple[bool, str]:
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return True, content
    except Exception as e:
        return False, f"Error reading file: {str(e)}"

def display_step_indicator():
    # Enhanced navigation bar styling
    st.markdown("""
    <style>
    /* Position container to overlay buttons */
    .nav-wrapper {
        position: relative;
    }
    .step-indicator {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1rem;
        padding: 1rem;
        background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        position: relative;
        z-index: 1;
        pointer-events: none;
    }
    .nav-arrow {
        padding: 0.5rem 1.2rem;
        border-radius: 8px;
        font-size: 24px;
        font-weight: bold;
        transition: all 0.3s ease;
        user-select: none;
        flex-shrink: 0;
        pointer-events: auto;
    }
    .nav-arrow-active {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        box-shadow: 0 2px 6px rgba(102, 126, 234, 0.4);
    }
    .nav-arrow-disabled {
        background: #e0e0e0;
        color: #9e9e9e;
    }
    .steps-container {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.5rem;
        flex: 1;
        overflow-x: auto;
        pointer-events: auto;
    }
    .steps-container::-webkit-scrollbar {
        height: 4px;
    }
    .steps-container::-webkit-scrollbar-thumb {
        background: #667eea;
        border-radius: 4px;
    }
    .step {
        padding: 0.5rem 1rem;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
        transition: all 0.3s ease;
        flex-shrink: 0;
    }
    .step-completed {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
        box-shadow: 0 2px 4px rgba(17, 153, 142, 0.3);
    }
    .step-active {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        box-shadow: 0 4px 8px rgba(102, 126, 234, 0.4);
        transform: scale(1.05);
    }
    .step-pending {
        background: #f5f5f5;
        color: #757575;
        border: 1px solid #e0e0e0;
    }
    /* Style and position the actual Streamlit buttons */
    .nav-wrapper button {
        position: absolute !important;
        top: 50% !important;
        transform: translateY(-50%) !important;
        width: 52px !important;
        height: 52px !important;
        border-radius: 8px !important;
        font-size: 24px !important;
        font-weight: bold !important;
        padding: 0 !important;
        z-index: 2 !important;
        opacity: 0 !important;
    }
    .nav-wrapper div[data-testid="column"]:first-child button {
        left: 16px !important;
    }
    .nav-wrapper div[data-testid="column"]:last-child button {
        right: 16px !important;
    }
    </style>
    """, unsafe_allow_html=True)
    
    current_step = st.session_state.current_step
    
    st.markdown('<div class="nav-wrapper">', unsafe_allow_html=True)
    
    # Build the unified navigation bar HTML
    nav_html = '<div class="step-indicator">'
    
    # Steps container
    nav_html += '<div class="steps-container">'
    for i, step in enumerate(REVIEW_STEPS):
        if i < st.session_state.current_step:
            status_class = "step-completed"
        elif i == st.session_state.current_step:
            status_class = "step-active"
        else:
            status_class = "step-pending"
        nav_html += f'<div class="step {status_class}">{step["icon"]} {step["name"]}</div>'
        if i < len(REVIEW_STEPS) - 1:
            nav_html += '<div style="color: #bbb; font-weight: bold;">→</div>'
    nav_html += '</div>'
    
    nav_html += '</div>'
    
    st.markdown(nav_html, unsafe_allow_html=True)
    
    # Functional buttons (invisible, positioned over the arrows)
    col1, col2, col3 = st.columns([0.5, 9, 0.5])
    with col1:
        if current_step > 0:
            if st.button("←", key="nav_back_func", help=f"Back to {REVIEW_STEPS[current_step - 1]['name']}", use_container_width=True):
                go_to_step(current_step - 1)
    with col3:
        if current_step < len(REVIEW_STEPS) - 1:
            if st.button("→", key="nav_next_func", type="primary", help=f"Next: {REVIEW_STEPS[current_step + 1]['name']}", use_container_width=True):
                go_to_step(current_step + 1)
    
    st.markdown('</div>', unsafe_allow_html=True)

def go_to_step(step_num: int):
    if step_num < len(REVIEW_STEPS):
        st.session_state.current_step = step_num
        st.rerun()

def mark_step_complete(step_num: int):
    st.session_state.completed_steps.add(step_num)

def display_side_by_side_file_review(file_path: Path, llm_review_key: str, file_language: str = 'text'):
    """Display file content and LLM review side by side"""
    
    # Read file content
    success, content = read_file_safe(file_path)
    
    # Get LLM review for this section
    llm_review = st.session_state.llm_review_sections.get(llm_review_key, {}).get('review', '')
    
    # Display in two columns
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="task-panel">', unsafe_allow_html=True)
        st.markdown(f'<div class="panel-header">📄 {file_path.name}</div>', unsafe_allow_html=True)
        
        if success:
            file_size = file_path.stat().st_size
            st.caption(f"Size: {file_size} bytes | Lines: {len(content.splitlines())}")
            st.code(content, language=file_language, line_numbers=True)
        else:
            st.error(content)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="llm-review-panel">', unsafe_allow_html=True)
        st.markdown('<div class="panel-header">🤖 LLM Review</div>', unsafe_allow_html=True)
        
        if llm_review:
            st.markdown(llm_review)
            
            # Add ability to edit/add review
            with st.expander("✏️ Edit LLM Review"):
                edited_review = st.text_area(
                    "Edit review content",
                    value=llm_review,
                    height=300,
                    key=f"edit_llm_{llm_review_key}"
                )
                if st.button("Save Changes", key=f"save_llm_{llm_review_key}"):
                    st.session_state.llm_review_sections[llm_review_key]['review'] = edited_review
                    st.success("✅ Review updated!")
                    st.rerun()
        else:
            st.markdown('<div class="no-review-message">📝 No LLM review available for this file.<br>Upload a review document or add manually below.</div>', unsafe_allow_html=True)
            
            # Add manual review
            with st.expander("➕ Add LLM Review Manually"):
                manual_review = st.text_area(
                    "Enter LLM review for this section",
                    height=300,
                    key=f"manual_llm_{llm_review_key}"
                )
                if st.button("Add Review", key=f"add_llm_{llm_review_key}"):
                    st.session_state.llm_review_sections[llm_review_key]['review'] = manual_review
                    st.success("✅ Review added!")
                    st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)

# Main App
def main():
    st.markdown('<div class="main-header">📋 TB Review Portal v2.1 - LLM Comparison</div>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")
        
        # Google Drive Authentication - Simple One-Click
        with st.expander("🔐 Google Drive Access", expanded=False):
            try:
                from streamlit_google_auth import show_google_login_ui
                show_google_login_ui()
            except ImportError:
                # Fallback if module not found
                st.markdown("### 🔓 Access Restricted Drive Files")
                
                st.markdown("""
                **Option 1: Make Files Public (Easiest)**
                1. Right-click the file in Google Drive
                2. Click "Share" → "Anyone with the link can view"
                3. Copy the link and paste in the portal
                
                **Option 2: Use Browser Cookies**
                1. Make sure you're logged into Google Drive in your browser
                2. Run in terminal:
                ```bash
                pip install browser-cookie3
                python3 setup_gdown_cookies.py
                ```
                3. The portal will use your browser's Google session
                """)
                
                # Simple cookie-based auth status
                cookie_file = Path.home() / ".cache" / "gdown" / "cookies.txt"
                if cookie_file.exists():
                    st.success("✅ Google authentication found")
                else:
                    st.info("ℹ️ Not authenticated")
        
        st.markdown("---")
        
        # LLM Review Upload
        with st.expander("🤖 LLM Review Document", expanded=True):
            st.markdown("**Upload or link to LLM review**")
            
            # File upload
            uploaded_review = st.file_uploader(
                "Upload review file",
                type=['txt', 'md', 'json', 'docx', 'csv'],
                help="Upload LLM review document (or export from Google Sheets as CSV)",
                key="llm_review_file"
            )
            
            if uploaded_review:
                temp_review = Path(tempfile.gettempdir()) / uploaded_review.name
                with open(temp_review, 'wb') as f:
                    f.write(uploaded_review.getbuffer())
                
                # Parse the review
                parsed_sections = parse_llm_review_file(temp_review)
                
                if parsed_sections:
                    st.session_state.llm_review_sections = merge_review_sections(
                        st.session_state.llm_review_sections,
                        parsed_sections
                    )
                    non_empty = len([s for s in parsed_sections.values() if s])
                    st.success(f"✅ Loaded {non_empty} section(s): {', '.join([k for k, v in parsed_sections.items() if v])}")
                else:
                    st.warning("⚠️ Could not parse review sections from file. Try a different format.")
            
            st.markdown("**OR**")
            
            # URL/Link input
            review_url = st.text_input(
                "Review document URL/Link",
                value=st.session_state.llm_review_url,
                placeholder="Google Sheets, Google Drive, Dropbox, or direct link",
                key="review_url_input"
            )
            
            if review_url != st.session_state.llm_review_url:
                st.session_state.llm_review_url = review_url
            
            if st.button("📥 Load from URL") and review_url:
                # Try to download
                # Determine file extension based on URL type
                if is_google_sheets_url(review_url):
                    temp_review = Path(tempfile.gettempdir()) / "llm_review_sheets.csv"
                else:
                    temp_review = Path(tempfile.gettempdir()) / "llm_review_download.txt"
                
                if download_from_url(review_url, temp_review):
                    parsed_sections = parse_llm_review_file(temp_review)
                    
                    if parsed_sections:
                        st.session_state.llm_review_sections = merge_review_sections(
                            st.session_state.llm_review_sections,
                            parsed_sections
                        )
                        non_empty = len([s for s in parsed_sections.values() if s])
                        st.success(f"✅ Loaded {non_empty} section(s)!")
                        st.rerun()
                    else:
                        st.error("❌ Could not parse review document. Check format.")
            
            # Show loaded sections count
            loaded_count = len([s for s in st.session_state.llm_review_sections.values() if s.get('review')])
            total_count = len(st.session_state.llm_review_sections)
            if loaded_count > 0:
                st.info(f"📚 {loaded_count}/{total_count} sections have LLM reviews")
        
        st.markdown("---")
        
        # Validator
        with st.expander("🔧 Validator", expanded=False):
            uploaded_validator = st.file_uploader("Upload Validator", type=['py'], key="val_up")
            if uploaded_validator:
                temp_validator = Path(tempfile.gettempdir()) / uploaded_validator.name
                with open(temp_validator, 'wb') as f:
                    f.write(uploaded_validator.getbuffer())
                st.session_state.validator_script_path = str(temp_validator)
        
        st.markdown("---")
        
        # API Keys Configuration
        with st.expander("🔑 API Keys", expanded=False):
            st.markdown("**Configure API keys for automatic LLM checks**")
            
            gemini_key = st.text_input(
                "Google Gemini API Key",
                value=st.session_state.api_keys.get('gemini', ''),
                type="password",
                help="Get your API key from https://aistudio.google.com/app/apikey",
                key="gemini_api_key_input"
            )
            
            if gemini_key != st.session_state.api_keys.get('gemini', ''):
                st.session_state.api_keys['gemini'] = gemini_key
                st.success("✅ Gemini API key saved!")
            
            # Model selection dropdown
            st.markdown("**Select Gemini Model**")
            selected_model = st.selectbox(
                "Model",
                options=list(GEMINI_MODELS.keys()),
                format_func=lambda x: GEMINI_MODELS[x],
                index=list(GEMINI_MODELS.keys()).index(st.session_state.selected_model) if st.session_state.selected_model in GEMINI_MODELS else 0,
                key="gemini_model_select",
                help="Choose the Gemini model to use for consistency checks"
            )
            
            if selected_model != st.session_state.selected_model:
                st.session_state.selected_model = selected_model
                st.success(f"✅ Model changed to: {GEMINI_MODELS[selected_model]}")
            
            if st.session_state.api_keys.get('gemini'):
                st.success("🟢 Gemini API configured")
                st.caption(f"Using: {GEMINI_MODELS[st.session_state.selected_model]}")
                st.caption("Auto-check enabled at Validator step")
            else:
                st.info("💡 Add your Gemini API key to enable automatic LLM consistency checks")
        
        st.markdown("---")
        
        # Progress
        st.markdown("### 📊 Progress")
        completed = len(st.session_state.completed_steps)
        total = len(REVIEW_STEPS)
        st.progress(completed / total)
        st.write(f"{completed}/{total} steps")
        
        # Quick navigation
        st.markdown("### 🗺️ Navigation")
        for step in REVIEW_STEPS:
            if st.button(f"{step['icon']} {step['name']}", key=f"nav_{step['id']}", use_container_width=True):
                go_to_step(step['id'])
    
    # Display step indicator
    display_step_indicator()
    
    # Route to current step
    current_step = st.session_state.current_step
    
    if current_step == 0:
        render_upload_step()
    elif current_step == 1:
        render_validator_step()
    elif current_step == 2:
        render_structure_check_step()
    elif current_step == 3:
        render_task_yaml_step()
    elif current_step == 4:
        render_solution_sh_step()
    elif current_step == 5:
        render_dockerfile_step()
    elif current_step == 6:
        render_llm_consistency_check_step()
    elif current_step == 7:
        render_model_comparison_step()
    elif current_step == 8:
        render_final_review_step()

# Step implementations (simplified - keeping main logic from v2)
def render_upload_step():
    st.markdown('<div class="section-header">📤 Step 1: Upload Task</div>', unsafe_allow_html=True)
    
    upload_method = st.radio("Choose upload method:", ["📋 Paste RLHF Content", "📁 Upload ZIP file", "🔗 Google Drive link"], horizontal=True)
    
    if upload_method == "📋 Paste RLHF Content":
        st.markdown("### 📋 Paste RLHF Form Content")
        st.info("Paste the entire RLHF conversation/form content. The portal will automatically extract Drive links, LLM reviews, UUID, slug, and validate everything.")
        
        rlhf_content = st.text_area(
            "RLHF Content",
            placeholder="Paste the full RLHF content here (including metadata, links, prompts, etc.)",
            height=300,
            help="Copy and paste everything from the RLHF form/conversation"
        )
        
        if st.button("🔍 Parse and Load", type="primary") and rlhf_content:
            with st.spinner("📊 Parsing RLHF content..."):
                parsed = parse_rlhf_content(rlhf_content)
                
                # Show extracted information
                st.markdown("### ✅ Extracted Information:")
                col1, col2 = st.columns(2)
                
                with col1:
                    if parsed['uuid']:
                        st.success(f"✅ UUID: `{parsed['uuid']}`")
                    else:
                        st.error("❌ UUID not found")
                    
                    if parsed['slug']:
                        st.success(f"✅ Slug: `{parsed['slug']}`")
                    else:
                        st.error("❌ Slug not found")
                    
                    if parsed['difficulty']:
                        st.success(f"✅ Difficulty: `{parsed['difficulty']}`")
                    
                    if parsed['domain']:
                        st.success(f"✅ Domain: `{parsed['domain']}`")
                
                with col2:
                    if parsed['drive_link']:
                        st.success(f"✅ Drive Link: `{parsed['drive_link'][:50]}...`")
                    else:
                        st.error("❌ Drive link not found")
                    
                    if parsed['llm_review_link']:
                        st.success(f"✅ LLM Review: `{parsed['llm_review_link'][:50]}...`")
                    else:
                        st.warning("⚠️ LLM Review link not found (optional)")
                
                # Validate UUID and slug match
                validation_passed = True
                if parsed['uuid'] and parsed['slug']:
                    if parsed['uuid'] in parsed['slug']:
                        st.success("✅ UUID matches slug")
                    else:
                        st.error("❌ UUID does not match slug!")
                        validation_passed = False
                
                # Download task from Drive
                if parsed['drive_link'] and validation_passed:
                    st.markdown("---")
                    st.markdown("### 📥 Downloading Task from Drive...")
                    
                    file_id = extract_drive_id(parsed['drive_link'])
                    if file_id:
                        work_dir = Path(tempfile.mkdtemp(prefix="tb_review_"))
                        zip_path = work_dir / "task.zip"
                        
                        try:
                            with st.spinner("📥 Downloading..."):
                                # Check for browser cookies first
                                cookie_file = Path.home() / '.cache' / 'gdown' / 'cookies.txt'
                                
                                success = False
                                
                                if cookie_file.exists():
                                    st.info("🔐 Using authenticated download (browser cookies)")
                                    import http.cookiejar
                                    import urllib.request
                                    
                                    # Load cookies
                                    cj = http.cookiejar.MozillaCookieJar(str(cookie_file))
                                    try:
                                        cj.load(ignore_discard=True, ignore_expires=True)
                                        st.success(f"✅ Loaded {len(cj)} cookies")
                                    except Exception as e:
                                        st.warning(f"Cookie load issue: {e}")
                                    
                                    # Set up opener with cookies
                                    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
                                    urllib.request.install_opener(opener)
                                    
                                    # Try direct download with cookies
                                    for attempt, url_format in enumerate([
                                        f"https://drive.google.com/uc?id={file_id}&export=download&confirm=t",
                                        f"https://drive.google.com/u/0/uc?id={file_id}&export=download",
                                    ], 1):
                                        try:
                                            st.info(f"Download attempt {attempt}...")
                                            urllib.request.urlretrieve(url_format, zip_path)
                                            if zip_path.exists() and zip_path.stat().st_size > 1000:
                                                success = True
                                                st.success(f"✅ Download succeeded (method {attempt})!")
                                                break
                                        except Exception as e:
                                            st.warning(f"Attempt {attempt} failed: {str(e)[:100]}")
                                
                                if not success:
                                    st.error("❌ Authenticated download failed. Please make the file public or download manually.")
                                    raise Exception("Download failed")
                            
                            st.success("✅ Downloaded from Drive!")
                            
                            # Extract and load
                            if extract_zip(zip_path, work_dir):
                                task_root = find_task_root(work_dir)
                                if task_root:
                                    st.session_state.uploaded_task_path = task_root
                                    
                                    # Store RLHF metadata for validation
                                    st.session_state.rlhf_metadata = {
                                        'uuid': parsed['uuid'],
                                        'slug': parsed['slug'],
                                        'prompt': parsed['prompt'],
                                        'difficulty': parsed['difficulty'],
                                        'domain': parsed['domain']
                                    }
                                    
                                    # Load task.yaml and validate
                                    task_yaml_paths = list(task_root.rglob("task.yaml"))
                                    if task_yaml_paths:
                                        task_yaml_path = task_yaml_paths[0]
                                        success, task_yaml_content = read_file_safe(task_yaml_path)
                                        if success:
                                            try:
                                                import yaml
                                                task_data = yaml.safe_load(task_yaml_content)
                                                
                                                st.markdown("### 🔍 Validation Results:")
                                                
                                                # Validate instruction matches
                                                if parsed['prompt'] and 'instruction' in task_data:
                                                    task_instruction = task_data['instruction'].strip()
                                                    rlhf_prompt = parsed['prompt'].strip()
                                                    
                                                    # Compare (allowing for minor formatting differences)
                                                    if task_instruction.replace('\n', ' ').replace('  ', ' ')[:500] == rlhf_prompt.replace('\n', ' ').replace('  ', ' ')[:500]:
                                                        st.success("✅ Prompt/Instruction matches task.yaml")
                                                    else:
                                                        st.warning("⚠️ Prompt differs from task.yaml instruction (check manually)")
                                                        with st.expander("Show difference"):
                                                            st.markdown("**RLHF Prompt (first 500 chars):**")
                                                            st.code(rlhf_prompt[:500])
                                                            st.markdown("**task.yaml instruction (first 500 chars):**")
                                                            st.code(task_instruction[:500])
                                                
                                                # Validate difficulty
                                                if parsed['difficulty'] and 'difficulty' in task_data:
                                                    if parsed['difficulty'].lower() == task_data['difficulty'].lower():
                                                        st.success(f"✅ Difficulty matches: {parsed['difficulty']}")
                                                    else:
                                                        st.error(f"❌ Difficulty mismatch: RLHF={parsed['difficulty']}, task.yaml={task_data['difficulty']}")
                                                
                                                # Validate domain
                                                if parsed['domain'] and 'category' in task_data:
                                                    rlhf_domain_normalized = parsed['domain'].lower().replace(' ', '-')
                                                    task_category = task_data['category'].lower()
                                                    if rlhf_domain_normalized == task_category:
                                                        st.success(f"✅ Domain matches: {parsed['domain']}")
                                                    else:
                                                        st.warning(f"⚠️ Domain differs: RLHF={parsed['domain']}, task.yaml={task_data['category']}")
                                            
                                            except Exception as e:
                                                st.warning(f"Could not validate task.yaml: {e}")
                                    
                                    # Load LLM review if available
                                    if parsed['llm_review_link']:
                                        st.markdown("### 📄 Loading LLM Review...")
                                        review_path = work_dir / "llm_review.tmp"
                                        if download_from_url(parsed['llm_review_link'], review_path):
                                            sections = parse_llm_review_file(review_path)
                                            if sections:
                                                st.session_state.llm_review_sections = sections
                                                st.success(f"✅ Loaded {len(sections)} review section(s)")
                                            else:
                                                st.warning("⚠️ Could not parse LLM review")
                                    
                                    mark_step_complete(0)
                                    st.success("✅ Task loaded successfully!")
                                    st.balloons()
                                    st.rerun()
                        
                        except Exception as e:
                            st.error(f"❌ Failed to download: {str(e)}")
                            st.markdown("""
                            **How to fix this:**
                            
                            **Option 1: Make the file public (Easiest)**
                            1. Go to Google Drive
                            2. Right-click the file → Share
                            3. Change to "Anyone with the link can view"
                            4. Try downloading again
                            
                            **Option 2: Authenticate gdown (One-time setup)**
                            ```bash
                            # In terminal:
                            pip install gdown
                            gdown --fuzzy "YOUR_DRIVE_LINK"
                            # Follow the browser prompt to log in
                            # After login once, it's cached for future downloads
                            ```
                            
                            **Option 3: Share with yourself**
                            - Share the file with your Google account email
                            - Make sure you're logged into that account in your browser
                            """)
                    else:
                        st.error("❌ Could not extract file ID from Drive link")
                elif not parsed['drive_link']:
                    st.error("❌ Cannot proceed without Drive link")
                elif not validation_passed:
                    st.error("❌ Fix validation errors before proceeding")
    
    elif upload_method == "📁 Upload ZIP file":
        uploaded_file = st.file_uploader("Upload ZIP", type=['zip'])
        if uploaded_file:
            work_dir = Path(tempfile.mkdtemp(prefix="tb_review_"))
            zip_path = work_dir / uploaded_file.name
            with open(zip_path, 'wb') as f:
                f.write(uploaded_file.getbuffer())
            
            if extract_zip(zip_path, work_dir):
                task_root = find_task_root(work_dir)
                if task_root:
                    st.session_state.uploaded_task_path = task_root
                    mark_step_complete(0)
                    st.success(f"✅ Task loaded")
    
    elif upload_method == "🔗 Google Drive link":
        st.markdown("### 📥 Download from Google Drive")
        
        drive_url = st.text_input(
            "Google Drive URL",
            placeholder="https://drive.google.com/file/d/1ABC123.../view or file ID",
            help="Paste the Google Drive sharing link or file ID"
        )
        
        # Instructions for restricted files
        with st.expander("ℹ️ For restricted/private files"):
            st.markdown("""
            **If your file requires authentication:**
            
            1. Make sure the file is shared with "Anyone with the link"
            2. Or use `gdown` authentication:
               ```bash
               # First time setup (in terminal):
               pip install gdown
               gdown --fuzzy "YOUR_DRIVE_LINK" -O test.zip
               # Follow the authentication prompt
               ```
            3. After authenticating once, the portal will use the same credentials
            
            **Sharing the file publicly (recommended):**
            - Right-click file in Drive → Share → Change to "Anyone with the link"
            """)
        
        if st.button("📥 Download from Drive", type="primary") and drive_url:
            file_id = extract_drive_id(drive_url)
            
            if not file_id:
                st.error("❌ Invalid Google Drive URL. Please paste a valid Drive link or file ID.")
            else:
                work_dir = Path(tempfile.mkdtemp(prefix="tb_review_"))
                zip_path = work_dir / "task.zip"
                
                try:
                    with st.spinner("📥 Downloading from Google Drive..."):
                        # Check for browser cookies first
                        cookie_file = Path.home() / '.cache' / 'gdown' / 'cookies.txt'
                        
                        success = False
                        
                        if cookie_file.exists():
                            st.info("🔐 Using authenticated download (browser cookies)")
                            import http.cookiejar
                            import urllib.request
                            
                            # Load cookies
                            cj = http.cookiejar.MozillaCookieJar(str(cookie_file))
                            try:
                                cj.load(ignore_discard=True, ignore_expires=True)
                                st.success(f"✅ Loaded {len(cj)} cookies")
                            except Exception as e:
                                st.warning(f"Cookie load issue: {e}")
                            
                            # Set up opener with cookies
                            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
                            urllib.request.install_opener(opener)
                            
                            # Try multiple download methods
                            for attempt, url_format in enumerate([
                                f"https://drive.google.com/uc?id={file_id}&export=download&confirm=t",
                                f"https://drive.google.com/u/0/uc?id={file_id}&export=download",
                            ], 1):
                                try:
                                    st.info(f"Download attempt {attempt}...")
                                    urllib.request.urlretrieve(url_format, zip_path)
                                    if zip_path.exists() and zip_path.stat().st_size > 1000:
                                        success = True
                                        st.success(f"✅ Download succeeded (method {attempt})!")
                                        break
                                except Exception as e:
                                    st.warning(f"Attempt {attempt} failed: {str(e)[:100]}")
                        
                        if not success:
                            st.error("❌ Authenticated download failed.")
                            st.markdown("""
                            **This file might require additional permissions.**
                            
                            **Try:**
                            1. Make the file public ("Anyone with link can view")
                            2. Download manually and use "📁 Upload ZIP file"
                            """)
                            raise Exception("Download failed or file is empty")
                    
                    st.success("✅ Downloaded from Drive!")
                    
                    # Extract and load
                    if extract_zip(zip_path, work_dir):
                        task_root = find_task_root(work_dir)
                        if task_root:
                            st.session_state.uploaded_task_path = task_root
                            mark_step_complete(0)
                            st.success(f"✅ Task loaded from Drive")
                            st.rerun()
                
                except Exception as e:
                    st.error(f"❌ Failed to download from Drive: {str(e)}")
                    st.markdown("""
                    **How to fix this:**
                    
                    **Option 1: Make the file public (Easiest)**
                    1. Go to Google Drive
                    2. Right-click the file → Share
                    3. Change to "Anyone with the link can view"
                    4. Try again
                    
                    **Option 2: Authenticate gdown (One-time)**
                    ```bash
                    # In terminal:
                    gdown --fuzzy "YOUR_DRIVE_LINK"
                    # Log in when browser opens
                    # Credentials are cached for future use
                    ```
                    
                    Check "🔐 Google Drive Access" in the sidebar for more options.
                    """)
    
    if st.session_state.uploaded_task_path:
        st.markdown("---")
        st.success(f"📁 Task loaded: `{st.session_state.uploaded_task_path.name}`")
        if st.button("Next: Run Validator →", type="primary"):
            go_to_step(1)

def render_validator_step():
    st.markdown('<div class="section-header">✅ Step 2: Validator</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.error("❌ No task uploaded")
        return
    
    if st.button("🚀 Run Validator", type="primary"):
        with st.spinner("🔍 Running validation..."):
            returncode, output, json_result = run_validator(
                st.session_state.uploaded_task_path,
                st.session_state.validator_script_path
            )
            st.session_state.validation_result = (returncode, json_result)
            st.session_state.validator_output = output
            if returncode == 0:
                mark_step_complete(1)
            st.rerun()
    
    # Show results if available
    if st.session_state.validation_result:
        returncode, json_result = st.session_state.validation_result
        if returncode == 0:
            st.success("✅ VALIDATION PASSED")
        else:
            st.error("❌ VALIDATION FAILED")
        
        with st.expander("📄 Details"):
            st.code(st.session_state.validator_output)
    
    st.markdown("---")
    
    # Early LLM Consistency Check trigger (if API key is configured)
    if st.session_state.api_keys.get('gemini'):
        st.markdown("### 🤖 Auto LLM Consistency Check")
        
        # Show status
        if st.session_state.llm_consistency_running:
            st.info("🔄 LLM consistency check is running in the background...")
            st.caption("You can continue reviewing other sections. Results will be ready at Step 7.")
        elif st.session_state.llm_consistency_result:
            st.success("✅ LLM consistency check completed! View results at Step 7.")
        else:
            st.info("💡 Trigger the LLM consistency check now to have results ready when you reach Step 7!")
            
            if st.button("🚀 Start LLM Consistency Check", type="secondary"):
                with st.spinner("🤖 Calling Gemini API..."):
                    # Generate prompt
                    success, prompt, error = generate_llm_consistency_prompt(st.session_state.uploaded_task_path)
                    
                    if not success:
                        st.error(f"❌ Failed to generate prompt: {error}")
                    else:
                        # Call Gemini API
                        st.session_state.llm_consistency_running = True
                        api_success, response = call_gemini_api(
                            prompt, 
                            st.session_state.api_keys['gemini'],
                            st.session_state.selected_model
                        )
                        st.session_state.llm_consistency_running = False
                        
                        if api_success:
                            st.session_state.llm_consistency_result = response
                            st.session_state.review_notes['llm_consistency_check'] = response
                            st.success("✅ LLM consistency check completed!")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error(f"❌ API Error: {response}")
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            go_to_step(0)
    with col2:
        if st.button("Next: Structure Check →", type="primary"):
            go_to_step(2)

def render_structure_check_step():
    st.markdown('<div class="section-header">🌳 Step 3: Structure Validation</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.error("❌ No task uploaded")
        return
    
    package_root = st.session_state.uploaded_task_path
    
    # Function to generate tree structure
    def generate_tree(path, prefix="", is_last=True, max_depth=6, current_depth=0):
        """Generate tree structure as string"""
        if current_depth > max_depth:
            return ""
        
        lines = []
        connector = "└── " if is_last else "├── "
        
        if current_depth > 0:
            lines.append(f"{prefix}{connector}{path.name}{'/' if path.is_dir() else ''}")
        else:
            lines.append(f"{path.name}/")
        
        if path.is_dir() and current_depth < max_depth:
            try:
                children = sorted(list(path.iterdir()), key=lambda p: (not p.is_dir(), p.name))
                for i, child in enumerate(children):
                    is_last_child = i == len(children) - 1
                    extension = "    " if is_last else "│   "
                    new_prefix = prefix + extension if current_depth > 0 else ""
                    lines.append(generate_tree(child, new_prefix, is_last_child, max_depth, current_depth + 1))
            except PermissionError:
                pass
        
        return "\n".join(lines)
    
    # Generate actual structure
    tree_output = generate_tree(package_root)
    
    st.markdown("### 📂 Current Task Structure")
    with st.expander("🌳 View Full Tree Structure", expanded=True):
        st.code(tree_output, language="text")
    
    st.markdown("---")
    
    # Validation checks
    st.markdown("### ✅ Structure Validation")
    
    issues = []
    warnings = []
    
    # Check for Tasks directory
    tasks_dir = package_root / "Tasks"
    if not tasks_dir.exists():
        issues.append("❌ Missing `Tasks/` directory at root level")
    else:
        # Check domain structure (excluding sft-task which has a different structure)
        domain_dirs = [d for d in tasks_dir.iterdir() if d.is_dir() and not d.name.startswith('.') and d.name != 'sft-task']
        if not domain_dirs:
            issues.append("❌ No domain directories found under `Tasks/`")
        else:
            for domain_dir in domain_dirs:
                domain = domain_dir.name
                
                # Check for task directories
                task_dirs = [d for d in domain_dir.iterdir() if d.is_dir() and not d.name.startswith('.')]
                
                if not task_dirs:
                    warnings.append(f"⚠️ No task directories found under `Tasks/{domain}/`")
                    continue
                
                for task_dir in task_dirs:
                    task_name = task_dir.name
                    
                    # Check required files
                    required_files = [
                        "Dockerfile",
                        "docker-compose.yaml",
                        "run-tests.sh",
                        "solution.sh",
                        "task.yaml"
                    ]
                    
                    for req_file in required_files:
                        if not (task_dir / req_file).exists():
                            issues.append(f"❌ Missing `{req_file}` in `{domain}/{task_name}/`")
                    
                    # Check tests directory
                    tests_dir = task_dir / "tests"
                    if not tests_dir.exists():
                        issues.append(f"❌ Missing `tests/` directory in `{domain}/{task_name}/`")
                    elif not (tests_dir / "test_outputs.py").exists():
                        issues.append(f"❌ Missing `test_outputs.py` in `{domain}/{task_name}/tests/`")
                    
                    # Check model-run-logs directory
                    model_logs_dir = task_dir / "model-run-logs"
                    if not model_logs_dir.exists():
                        warnings.append(f"⚠️ Missing `model-run-logs/` in `{domain}/{task_name}/`")
                    else:
                        # Check for golden-solution-log
                        if not (model_logs_dir / "golden-solution-log").exists():
                            warnings.append(f"⚠️ Missing `golden-solution-log/` in `{domain}/{task_name}/model-run-logs/`")
    
    # Check for sft-task directory
    sft_task_dir = package_root / "Tasks" / "sft-task"
    if not sft_task_dir.exists() and tasks_dir.exists():
        warnings.append("⚠️ Missing `Tasks/sft-task/` directory for SFT notebooks")
    else:
        # Check for SFT notebooks for each difficulty
        difficulties = []
        if tasks_dir.exists():
            for domain_dir in tasks_dir.iterdir():
                if domain_dir.is_dir() and not domain_dir.name.startswith('.') and domain_dir.name != 'sft-task':
                    for task_dir in domain_dir.iterdir():
                        if task_dir.is_dir() and '-hard' in task_dir.name:
                            difficulties.append('hard')
                        elif '-medium' in task_dir.name:
                            difficulties.append('medium')
                        elif '-easy' in task_dir.name:
                            difficulties.append('easy')
        
        if sft_task_dir.exists():
            for difficulty in set(difficulties):
                sft_files = list(sft_task_dir.glob(f"*-{difficulty}*.ipynb"))
                if not sft_files:
                    warnings.append(f"⚠️ Missing SFT notebook for difficulty: {difficulty} in `Tasks/sft-task/`")
    
    # Display results
    if not issues and not warnings:
        st.success("✅ **Structure validation passed!** All required files and directories are present.")
        mark_step_complete(2)
    else:
        if issues:
            st.error(f"**Found {len(issues)} critical issue(s):**")
            for issue in issues:
                st.markdown(issue)
        
        if warnings:
            st.warning(f"**Found {len(warnings)} warning(s):**")
            for warning in warnings:
                st.markdown(warning)
    
    st.markdown("---")
    
    # Expected structure reference
    with st.expander("📖 View Expected Structure", expanded=False):
        expected_structure = """tb-<domain>-<slug>/
│
├── Tasks/
│   ├── <domain>/
│   │   ├── <uuid1>-terminal-bench-<slug>-hard/
│   │   │   ├── Dockerfile
│   │   │   ├── docker-compose.yaml
│   │   │   ├── run-tests.sh
│   │   │   ├── solution.sh
│   │   │   ├── task.yaml
│   │   │   ├── src/ (optional)
│   │   │   ├── tests/
│   │   │   │   └── test_outputs.py
│   │   │   └── model-run-logs/
│   │   │       ├── golden-solution-log/
│   │   │       ├── claude-sonnet-4-5-20250929/
│   │   │       └── qwen3-coder-480b-a35b-instruct/
│   │   │
│   │   ├── <uuid2>-terminal-bench-<slug>-medium/
│   │   │   ├── Dockerfile
│   │   │   ├── docker-compose.yaml
│   │   │   ├── run-tests.sh
│   │   │   ├── solution.sh
│   │   │   ├── task.yaml
│   │   │   ├── src/ (optional)
│   │   │   ├── tests/
│   │   │   │   └── test_outputs.py
│   │   │   └── model-run-logs/
│   │   │       ├── golden-solution-log/
│   │   │       ├── claude-sonnet-4-5-20250929/
│   │   │       └── qwen3-coder-480b-a35b-instruct/
│   │   │
│   │   └── <uuid3>-terminal-bench-<slug>-easy/
│   │       ├── Dockerfile
│   │       ├── docker-compose.yaml
│   │       ├── run-tests.sh
│   │       ├── solution.sh
│   │       ├── task.yaml
│   │       ├── src/ (optional)
│   │       ├── tests/
│   │       │   └── test_outputs.py
│   │       └── model-run-logs/
│   │           ├── golden-solution-log/
│   │           ├── claude-sonnet-4-5-20250929/
│   │           └── qwen3-coder-480b-a35b-instruct/
│   │
│   └── sft-task/
│       ├── terminal-bench-<slug>-hard-sft.ipynb
│       ├── terminal-bench-<slug>-medium-sft.ipynb
│       └── terminal-bench-<slug>-easy-sft.ipynb"""
        st.code(expected_structure, language="text")
    
    st.markdown("---")
    
    # Navigation
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            go_to_step(1)
    with col2:
        if st.button("Next: task.yaml →", type="primary"):
            go_to_step(3)

def render_task_yaml_step():
    st.markdown('<div class="section-header">📋 Step 4: Review task.yaml</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.error("❌ No task uploaded")
        return
    
    # Find actual task directory with task.yaml
    package_root = st.session_state.uploaded_task_path
    task_yaml_path = package_root / "task.yaml"
    
    # If not found directly, search in Tasks/ subdirectory
    if not task_yaml_path.exists():
        task_yamls = list(package_root.rglob("task.yaml"))
        if task_yamls:
            task_yaml_path = task_yamls[0]
        else:
            st.error("❌ task.yaml not found in package")
            return
    
    if task_yaml_path.exists():
        display_side_by_side_file_review(task_yaml_path, 'task_yaml', 'yaml')
        
        st.markdown("### 📝 Your Review Notes")
        notes = st.text_area("Notes", value=st.session_state.review_notes.get('task_yaml', ''), key="notes_yaml")
        st.session_state.review_notes['task_yaml'] = notes
        
        if st.checkbox("✅ Mark as reviewed", key="yaml_reviewed"):
            mark_step_complete(3)
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            go_to_step(2)
    with col2:
        if st.button("Next: solution.sh →", type="primary"):
            go_to_step(4)

def render_solution_sh_step():
    st.markdown('<div class="section-header">🔧 Step 5: Review solution.sh</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.error("❌ No task uploaded")
        return
    
    # Find actual task directory with solution.sh
    package_root = st.session_state.uploaded_task_path
    solution_path = package_root / "solution.sh"
    
    # If not found directly, search in Tasks/ subdirectory
    if not solution_path.exists():
        solutions = list(package_root.rglob("solution.sh"))
        if solutions:
            solution_path = solutions[0]
        else:
            st.error("❌ solution.sh not found in package")
            return
    
    if solution_path.exists():
        display_side_by_side_file_review(solution_path, 'solution_sh', 'bash')
        
        st.markdown("### 📝 Your Review Notes")
        notes = st.text_area("Notes", value=st.session_state.review_notes.get('solution_sh', ''), key="notes_solution")
        st.session_state.review_notes['solution_sh'] = notes
        
        if st.checkbox("✅ Mark as reviewed", key="solution_reviewed"):
            mark_step_complete(4)
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            go_to_step(3)
    with col2:
        if st.button("Next: Dockerfile →", type="primary"):
            go_to_step(5)

def render_dockerfile_step():
    st.markdown('<div class="section-header">🐳 Step 6: Review Dockerfile</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.error("❌ No task uploaded")
        return
    
    # Find actual task directory with Dockerfile
    package_root = st.session_state.uploaded_task_path
    dockerfile_path = package_root / "Dockerfile"
    
    # If not found directly, search in Tasks/ subdirectory
    if not dockerfile_path.exists():
        dockerfiles = list(package_root.rglob("Dockerfile"))
        if dockerfiles:
            dockerfile_path = dockerfiles[0]
        else:
            st.error("❌ Dockerfile not found in package")
            return
    
    if dockerfile_path.exists():
        display_side_by_side_file_review(dockerfile_path, 'dockerfile', 'dockerfile')
        
        st.markdown("### 📝 Your Review Notes")
        notes = st.text_area("Notes", value=st.session_state.review_notes.get('dockerfile', ''), key="notes_docker")
        st.session_state.review_notes['dockerfile'] = notes
        
        if st.checkbox("✅ Mark as reviewed", key="docker_reviewed"):
            mark_step_complete(5)
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            go_to_step(4)
    with col2:
        if st.button("Next: LLM Check →", type="primary"):
            go_to_step(6)

def render_llm_consistency_check_step():
    st.markdown('<div class="section-header">🤖 Step 7: LLM Consistency Check</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.warning("⚠️ Please upload a task first")
        return
    
    # Check if we have pre-computed results from early trigger
    if st.session_state.llm_consistency_result:
        st.success("✅ LLM Consistency Check Results (Auto-Generated)")
        st.markdown("### 🎯 Analysis Results")
        
        with st.expander("📊 View Full Analysis", expanded=True):
            st.markdown(st.session_state.llm_consistency_result)
        
        st.info("💡 These results were generated automatically when you clicked the early trigger button at the Validator step!")
        
        # Option to re-run or edit
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Re-run Analysis", use_container_width=True):
                if st.session_state.api_keys.get('gemini'):
                    with st.spinner("🤖 Calling Gemini API..."):
                        success, prompt, error = generate_llm_consistency_prompt(st.session_state.uploaded_task_path)
                        if success:
                            api_success, response = call_gemini_api(
                                prompt, 
                                st.session_state.api_keys['gemini'],
                                st.session_state.selected_model
                            )
                            if api_success:
                                st.session_state.llm_consistency_result = response
                                st.session_state.review_notes['llm_consistency_check'] = response
                                st.success("✅ Analysis re-run completed!")
                                st.rerun()
                            else:
                                st.error(f"❌ API Error: {response}")
                        else:
                            st.error(f"❌ Failed: {error}")
                else:
                    st.warning("⚠️ Please configure Gemini API key in sidebar settings")
        
        with col2:
            if st.button("✏️ Edit/Replace Results", use_container_width=True):
                st.session_state.llm_consistency_result = None
                st.rerun()
        
        st.markdown("---")
        
        # Navigation buttons
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("🔙 Previous Step", use_container_width=True):
                go_to_step(5)
                st.rerun()
        
        with col2:
            if st.button("✅ Mark Complete & Continue", use_container_width=True, type="primary"):
                mark_step_complete(6)
                go_to_step(7)
                st.rerun()
        
        with col3:
            if st.button("⏭️ Skip This Step", use_container_width=True):
                go_to_step(7)
                st.rerun()
        
        return  # Exit early since we already have results
    
    # If no pre-computed results, show the manual workflow
    st.info("""
    ### 🔍 Terminal-Bench Ultimate Task Validation (v3.0)
    
    This step generates a **comprehensive auditor-grade prompt** that performs:
    
    **10 Critical Validation Checks:**
    1. ✅ Ultimate Hardcoded Values Detection (zero tolerance)
    2. ✅ Cross-File Alignment & "Provided Files" Validation
    3. ✅ Self-Validation Test Detection (CRITICAL)
    4. ✅ Malpractice & Security Analysis
    5. ✅ Task Type Consistency & Debugging Validation
    6. ✅ Performance & Resource Requirements
    7. ✅ Test Quality & Implementation-Based Tests
    8. ✅ Hidden Constraint Detection
    9. ✅ Model Peeking Prevention
    10. ✅ Complete Integrity Validation
    
    **Copy the prompt below and paste it into any LLM for expert-level analysis.**
    """)
    
    # Option to auto-run if API key is configured
    if st.session_state.api_keys.get('gemini'):
        st.markdown("### 🚀 Quick Auto-Check")
        st.info("💡 You have Gemini API configured. Click below to run the check automatically!")
        
        if st.button("🤖 Run Auto Check with Gemini", type="primary"):
            with st.spinner("🤖 Calling Gemini API..."):
                success, prompt, error = generate_llm_consistency_prompt(st.session_state.uploaded_task_path)
                
                if not success:
                    st.error(f"❌ Failed to generate prompt: {error}")
                else:
                    api_success, response = call_gemini_api(
                        prompt, 
                        st.session_state.api_keys['gemini'],
                        st.session_state.selected_model
                    )
                    
                    if api_success:
                        st.session_state.llm_consistency_result = response
                        st.session_state.review_notes['llm_consistency_check'] = response
                        st.success("✅ Analysis completed!")
                        st.balloons()
                        st.rerun()
                    else:
                        st.error(f"❌ API Error: {response}")
        
        st.markdown("---")
        st.markdown("### 📋 OR: Manual Workflow")
    
    # Generate the comprehensive LLM prompt using the function
    success, llm_prompt, error = generate_llm_consistency_prompt(st.session_state.uploaded_task_path)
    
    if not success:
        st.error(f"❌ {error}")
        st.info("Make sure all required files are in the uploaded task package.")
        return
    
    # Quick action workflow
    st.markdown("### 🚀 Quick Workflow (3 Steps)")
    
    st.info("""
    **Step 1:** Copy the prompt (click button below)
    **Step 2:** Open your preferred LLM (click button below)  
    **Step 3:** Paste the prompt (Ctrl+V / Cmd+V) and press Enter
    """)
    
    # Step 1: Copy prompt
    st.markdown("#### 📋 Step 1: Copy Prompt")
    
    with st.expander("📋 View & Copy Full Prompt", expanded=True):
        st.code(llm_prompt, language="markdown")
        st.warning("⚠️ **To Copy:** Click inside the box above, press Ctrl+A (or Cmd+A on Mac) to select all, then Ctrl+C (or Cmd+C) to copy.")
    
    st.markdown("---")
    
    # Step 2: Open LLM
    st.markdown("#### 🌐 Step 2: Open LLM (New Tab)")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <a href="https://chat.openai.com/" target="_blank">
            <button style="
                background-color: #10a37f;
                color: white;
                padding: 0.5rem 1rem;
                border: none;
                border-radius: 0.5rem;
                cursor: pointer;
                width: 100%;
                font-size: 14px;
                font-weight: 600;
            ">
                💬 Open ChatGPT
            </button>
        </a>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <a href="https://claude.ai/new" target="_blank">
            <button style="
                background-color: #6B4FBB;
                color: white;
                padding: 0.5rem 1rem;
                border: none;
                border-radius: 0.5rem;
                cursor: pointer;
                width: 100%;
                font-size: 14px;
                font-weight: 600;
            ">
                🤖 Open Claude
            </button>
        </a>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <a href="https://gemini.google.com/app" target="_blank">
            <button style="
                background-color: #4285f4;
                color: white;
                padding: 0.5rem 1rem;
                border: none;
                border-radius: 0.5rem;
                cursor: pointer;
                width: 100%;
                font-size: 14px;
                font-weight: 600;
            ">
                ✨ Open Gemini
            </button>
        </a>
        """, unsafe_allow_html=True)
    
    st.caption("👆 Click any button to open the LLM in a new tab, then paste the prompt you copied")
    
    st.markdown("---")
    
    # Paste LLM response section
    st.markdown("### 📝 Paste LLM Analysis Response (Optional)")
    st.info("After getting the analysis from ChatGPT/Claude/Gemini, paste it here for your records:")
    
    llm_response = st.text_area(
        "LLM Analysis Response",
        placeholder="Paste the LLM's response here...\n\nCONSISTENCY SCORE: X/10\n\nSUMMARY:\n...",
        height=300,
        key="llm_consistency_response"
    )
    
    if llm_response:
        # Save to session state
        if 'review_notes' not in st.session_state:
            st.session_state.review_notes = {}
        st.session_state.review_notes['llm_consistency_check'] = llm_response
        st.success("✅ Analysis saved! It will be included in the Final Review.")
    
    st.markdown("---")
    
    # Navigation buttons
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        if st.button("🔙 Previous Step", use_container_width=True):
            go_to_step(5)
            st.rerun()
    
    with col2:
        if st.button("✅ Mark Complete & Continue", use_container_width=True, type="primary"):
            mark_step_complete(6)
            go_to_step(7)
            st.rerun()
    
    with col3:
        if st.button("⏭️ Skip This Step", use_container_width=True):
            go_to_step(7)
            st.rerun()
    
    st.markdown("---")
    st.success("""
    ✨ **Terminal-Bench Ultimate Auditor v3.0** ✨
    
    This comprehensive validation catches **CRITICAL violations** including:
    - 🚫 Hardcoded values (even disguised ones)
    - 🚫 "Provided files" mismatches
    - 🚫 Self-validating tests
    - 🚫 Hidden test constraints
    - 🚫 Debugging tasks that generate instead of fix
    - 🚫 Test manipulation and security issues
    
    **Zero tolerance for critical violations = Bulletproof task quality!**
    """)

def render_model_comparison_step():
    st.markdown('<div class="section-header">📊 Step 8: Model Test Results Comparison</div>', unsafe_allow_html=True)
    
    if not st.session_state.uploaded_task_path:
        st.error("❌ No task uploaded")
        return
    
    task_path = st.session_state.uploaded_task_path
    
    # Look for model-run-logs directory
    if (task_path / "Tasks").exists():
        # Find the actual task directory under Tasks
        task_dirs = list((task_path / "Tasks").rglob("task.yaml"))
        if task_dirs:
            actual_task_dir = task_dirs[0].parent
            model_logs_dir = actual_task_dir / "model-run-logs"
        else:
            model_logs_dir = task_path / "model-run-logs"
    else:
        model_logs_dir = task_path / "model-run-logs"
    
    if not model_logs_dir.exists():
        st.warning("📁 No model-run-logs directory found in this task.")
        st.info("Model test results would appear here if the task includes model execution logs.")
    else:
        st.markdown("### 🤖 Test Results Comparison")
        
        # Find all model result directories
        model_dirs = sorted([d for d in model_logs_dir.iterdir() if d.is_dir()])
        
        if not model_dirs:
            st.info("No model results found in model-run-logs directory.")
        else:
            st.success(f"Found {len(model_dirs)} model result(s)")
            
            # Parse all results.json files
            all_test_results = {}
            test_names = set()
            
            for model_dir in model_dirs:
                model_name = model_dir.name
                results_file = model_dir / "results.json"
                
                if results_file.exists():
                    success, content = read_file_safe(results_file)
                    if success:
                        try:
                            data = json.loads(content)
                            # Extract parser_results (test results)
                            # Try multiple possible structures
                            test_results = None
                            
                            # Structure 1: results[0].parser_results (Terminal Bench format)
                            if 'results' in data and len(data['results']) > 0 and 'parser_results' in data['results'][0]:
                                test_results = data['results'][0]['parser_results']
                            # Structure 2: test_results.parser_results
                            elif 'test_results' in data and 'parser_results' in data['test_results']:
                                test_results = data['test_results']['parser_results']
                            # Structure 3: parser_results at top level
                            elif 'parser_results' in data:
                                test_results = data['parser_results']
                            
                            if test_results:
                                all_test_results[model_name] = test_results
                                test_names.update(test_results.keys())
                        except Exception as e:
                            st.warning(f"Could not parse {model_name}: {str(e)}")
                            pass
            
            if all_test_results:
                # Create 3-column comparison view
                st.markdown("### 📊 Test Results by Model")
                
                # Prepare data for display
                test_names_sorted = sorted(test_names)
                
                # Create comparison data
                comparison_data = []
                for test_name in test_names_sorted:
                    row = {"Test": test_name.replace('test_', '').replace('_', ' ').title()}
                    for model_name in sorted(all_test_results.keys()):
                        result = all_test_results[model_name].get(test_name, "N/A")
                        # Format result with emoji
                        if result == "passed":
                            row[model_name] = "✅ Passed"
                        elif result == "failed":
                            row[model_name] = "❌ Failed"
                        elif result == "skipped":
                            row[model_name] = "⏭️ Skipped"
                        else:
                            row[model_name] = result
                    comparison_data.append(row)
                
                # Display as dataframe
                import pandas as pd
                df = pd.DataFrame(comparison_data)
                
                # Apply styling
                st.dataframe(
                    df,
                    use_container_width=True,
                    height=600
                )
                
                # Summary statistics
                st.markdown("### 📈 Summary Statistics")
                summary_cols = st.columns(len(all_test_results))
                
                for idx, (model_name, test_results) in enumerate(sorted(all_test_results.items())):
                    with summary_cols[idx]:
                        passed = sum(1 for v in test_results.values() if v == "passed")
                        failed = sum(1 for v in test_results.values() if v == "failed")
                        total = len(test_results)
                        
                        st.metric(
                            label=model_name,
                            value=f"{passed}/{total}",
                            delta=f"{(passed/total*100):.1f}%" if total > 0 else "0%"
                        )
                        
                        if failed > 0:
                            st.error(f"❌ {failed} failed")
                
                # Expandable details per model
                st.markdown("### 🔍 Detailed Results")
                for model_name in sorted(all_test_results.keys()):
                    with st.expander(f"📊 {model_name} - Full JSON"):
                        results_file = model_logs_dir / model_name / "results.json"
                        success, content = read_file_safe(results_file)
                        if success:
                            try:
                                data = json.loads(content)
                                st.json(data)
                            except:
                                st.code(content, language='json')
            else:
                st.warning("No valid results.json files found in model directories.")
    
    # Review notes
    st.markdown("### 📝 Model Comparison Notes")
    notes = st.text_area("Your notes on model performance", 
                        value=st.session_state.review_notes.get('model_results', ''), 
                        key="notes_models",
                        height=150)
    st.session_state.review_notes['model_results'] = notes
    
    if st.checkbox("✅ Mark as reviewed", key="models_reviewed"):
        mark_step_complete(7)
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            go_to_step(6)
    with col2:
        if st.button("Next: Final Review →", type="primary"):
            go_to_step(8)

def render_final_review_step():
    st.markdown('<div class="section-header">🎯 Step 9: Final Review</div>', unsafe_allow_html=True)
    
    st.markdown("### 📊 Review Summary")
    completed = len(st.session_state.completed_steps)
    total = len(REVIEW_STEPS) - 1
    st.metric("Completed Steps", f"{completed}/{total}")
    
    # Show LLM Consistency Check if completed
    if st.session_state.review_notes.get('llm_consistency_check'):
        st.markdown("---")
        st.markdown("### 🤖 LLM Consistency Check Results")
        with st.expander("View Full Analysis", expanded=True):
            st.markdown(st.session_state.review_notes['llm_consistency_check'])
    
    # Show other review notes
    if st.session_state.review_notes:
        st.markdown("---")
        st.markdown("### 📝 Review Notes")
        for section, notes in st.session_state.review_notes.items():
            if section != 'llm_consistency_check' and notes:
                st.markdown(f"**{section.replace('_', ' ').title()}:**")
                st.text(notes)
                st.markdown("---")
    
    # Export
    st.markdown("### 📥 Export Review")
    if st.button("📥 Export Review Report", type="primary"):
        report = {
            "timestamp": datetime.now().isoformat(),
            "task_path": str(st.session_state.uploaded_task_path),
            "review_notes": st.session_state.review_notes,
            "llm_reviews": {k: v['review'] for k, v in st.session_state.llm_review_sections.items() if v.get('review')},
            "validation_result": st.session_state.validation_result[1] if st.session_state.validation_result else None
        }
        
        report_json = json.dumps(report, indent=2)
        st.download_button(
            "💾 Download Report (JSON)",
            report_json,
            file_name=f"review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )

if __name__ == "__main__":
    main()

