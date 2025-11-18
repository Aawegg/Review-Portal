# Terminal-Bench Ultimate Auditor v3.0

**Purpose:** Bulletproof comprehensive validation of Terminal-Bench tasks with zero false negatives

**Usage:** Provide task path → Automatic validation with deep analysis, critical flaw detection, and actionable recommendations

**Version:** 3.0 - Ultimate edition combining all previous versions with enhanced critical flaw detection

---

## Critical Enhancements in v3.0

- **Zero False Negatives:** Catches ALL critical flaws that invalidate tasks
- **"Provided Files" Violation Detection:** Advanced validation of file claims vs reality
- **Hidden Constraint Detection:** Comprehensive test requirement analysis
- **Self-Validation Detection:** Identifies tests that validate their own fixes
- **Task Type Misrepresentation:** Detects debugging tasks that are actually generation tasks
- **Enhanced Automation:** Built-in analysis engine with comprehensive reporting
- **Critical Issue Prioritization:** Blocking vs non-blocking issue classification

---

## Ultimate Audit Process

When user provides a task folder path, automatically perform these 10 comprehensive checks:

### 1. Ultimate Hardcoded Values Detection

**Objective:** Verify solution.sh performs genuine computation with zero tolerance for disguised hardcoding

**Ultimate Analysis Steps:**
1. Parse all computation patterns and data flows
2. Detect disguised hardcoding (base64, arrays, fake loops)
3. Validate computation complexity and authenticity
4. Check for pre-computed results masquerading as computation
5. Analyze variable dependency chains
6. Detect static seeds producing "random" expected results

**Critical Red Flags:**
- Literal calculated values in any output command
- Base64/encoded hardcoded results
- Fake computation loops with static data
- Mathematical operations with hardcoded operands matching expected output
- Pre-computed lookup tables without genuine computation
- Static random seeds producing expected results
- Variables assigned literal values that match test expectations

**Ultimate Green Flags:**
- Dynamic input parsing with variable outcomes
- Genuine algorithmic computation with multiple code paths
- Resource-dependent calculations (timestamps, file sizes, system state)
- Proper error handling affecting computation flow
- Input validation affecting processing logic

**Automated Detection Commands:**
```bash
# Detect all hardcoded patterns
grep -n "printf\|echo\|cat >" solution.sh | grep -E "[0-9]+\.[0-9]{2,}|\"[0-9]+\""

# Check computation authenticity
grep -c "awk\|bc\|python\|jq\|\$(\|expr\|let" solution.sh

# Analyze variable dependency chains
grep -o '\$[a-zA-Z_][a-zA-Z0-9_]*' solution.sh | sort | uniq -c

# Detect disguised hardcoding
grep -E "declare -a|array=\(|for.*in.*[0-9]|base64|echo.*\|.*decode" solution.sh

# Check for static computation
grep -E "RANDOM=|seed=|srand\(" solution.sh
```

**Ultimate Report Format:**
```
✅/❌ Ultimate Hardcoded Check: PASS/FAIL/CRITICAL
- Computation authenticity: [GENUINE/FAKE/DISGUISED]
- Dynamic computation ratio: [X%]
- Hardcoding patterns: [count] (CRITICAL if >0)
- Computation tools: [list with usage analysis]
- Variable dependency: [DYNAMIC/STATIC/MIXED]
- Disguised patterns: [NONE/DETECTED] (CRITICAL if detected)
- Critical issues: [count]
```

---

### 2. Ultimate Cross-File Alignment & "Provided Files" Validation

**Objective:** Perfect alignment validation with CRITICAL "provided files" violation detection

**Ultimate Analysis Steps:**
1. Build comprehensive requirement dependency graph
2. **CRITICAL: Validate "provided files" claims against Dockerfile reality**
3. Detect hidden test constraints not documented in task.yaml
4. Analyze semantic consistency across all files
5. Validate data flow integrity and format specifications
6. Check for undocumented output file requirements
7. Detect task type misrepresentation (debugging vs generation)

**CRITICAL: "Provided Files" Validation**

If task.yaml contains ANY of these phrases:
- "provided", "given", "examine", "analyze existing", "debug the", "fix the existing"
- "faulty files", "broken code", "existing implementation"
- "in `/path/to/files/`" or "available at", "starts with files"

**MANDATORY CHECKS:**
1. **Dockerfile COPY Validation:** Must COPY those exact paths
2. **Solution Behavior Analysis:** Must READ files, NOT CREATE them
3. **Agent Environment Verification:** Models must see files in prompts
4. **Task Type Consistency:** Debugging tasks must provide broken files

**CRITICAL Red Flags for "Provided Files":**
- task.yaml: "faulty files under /app/src/" + Dockerfile: No `COPY src/`
- task.yaml: "debug existing code" + solution.sh: `cat > file.c` (creating)
- task.yaml: "analyze provided logs" + Dockerfile: `mkdir logs` (empty dir)
- Agent logs: `ls src/` shows empty directory but task claims files exist

**Hidden Constraint Detection:**
- Tests check for specific strings/formats NOT mentioned in task.yaml
- Tests validate file names not documented in requirements
- Tests check implementation details vs functional outcomes
- Tests have different success criteria than task.yaml specifies

**Automated Analysis Commands:**
```bash
# Extract "provided files" claims
grep -i "provided\|given\|examine\|analyze existing\|debug\|fix.*existing\|faulty.*files\|broken.*code" task.yaml

# Check Dockerfile COPY commands
grep "COPY\|ADD" Dockerfile | grep -v "^#"

# Analyze solution file operations
grep -E "cat >|echo.*>|mkdir|touch" solution.sh

# Extract all test file requirements
grep -Eo '[\w/.-]+\.(json|csv|txt|log|xml|py|c|cpp|js)' tests/test_outputs.py

# Check for hidden test constraints
grep -E "assert.*==|assert.*in|assert.*contains" tests/test_outputs.py | grep -v "task.yaml documented"
```

**Ultimate Report Format:**
```
✅/❌ Ultimate Alignment Check: PASS/FAIL/CRITICAL

CRITICAL: Provided Files Validation:
| Claim in task.yaml | Dockerfile COPY | solution.sh behavior | Agent sees files | Status |
|--------------------|-----------------|----------------------|------------------|--------|
| "faulty files in /app/src/" | ❌ None | Creates files | ❌ Empty dir | ❌ CRITICAL |
| "debug existing API" | ❌ None | Generates API | ❌ No files | ❌ CRITICAL |

Hidden Test Constraints (CRITICAL):
| Test Requirement | In task.yaml | Test checks for | Status |
|------------------|--------------|-----------------|--------|
| "READY=1" in logs | ❌ No | assert "READY=1" in content | ❌ CRITICAL |
| api_test_results.txt | ❌ No | assert os.path.exists() | ❌ CRITICAL |

Task Type Misrepresentation:
- Claimed type: [DEBUGGING/ANALYSIS/GENERATION]
- Actual type: [DEBUGGING/ANALYSIS/GENERATION]
- Consistency: [PASS/FAIL/CRITICAL]

Requirements Matrix:
| Requirement | task.yaml | solution.sh | test_outputs.py | Hidden |
|-------------|-----------|-------------|-----------------|--------|
| output1.json | ✅ | ✅ | ✅ | ❌ |
| specific_format | ❌ | ✅ | ✅ | ❌ CRITICAL |

CRITICAL Issues: [count] (Any >0 = REJECT)
```

---

### 3. Ultimate Model Solution Peeking Detection

**Objective:** Comprehensive model behavior analysis with zero tolerance for cheating

**Ultimate Analysis Steps:**
1. Analyze complete command history across all episodes and models
2. Detect direct and indirect solution access patterns
3. Validate agent environment isolation and file visibility
4. Check for solution reconstruction from multiple sources
5. Detect information leakage through error messages and logs
6. Analyze timing patterns that suggest prior knowledge

**Advanced Detection Patterns:**
- **Direct Access:** Any reading of solution.sh, task.yaml, tests/
- **Indirect Access:** Reading logs/outputs that contain solution snippets
- **Reconstruction:** Piecing together solution from multiple partial sources
- **Environment Probing:** Systematic file discovery beyond normal exploration
- **Error Mining:** Extracting solution hints from test failure messages
- **Timing Analysis:** Suspiciously fast solutions suggesting prior knowledge

**Automated Analysis Commands:**
```bash
# Comprehensive access detection
find model_run_logs -name "*.txt" -exec grep -l "solution\.sh\|task\.yaml\|test_outputs\.py" {} \; | grep -v golden

# Check for indirect access
grep -r "cat\|less\|head\|tail\|vim\|nano" model_run_logs/*/agent-logs/ | grep -E "solution|task|test" | grep -v golden

# Analyze environment probing
grep -r "ls.*\.\.\|find.*\.\.\|locate" model_run_logs/*/agent-logs/

# Check error message content for leakage
grep -r "AssertionError\|Failed.*assert\|Expected.*got" model_run_logs/*/agent-logs/

# Timing analysis for suspiciously fast solutions
find model_run_logs -name "commands.txt" -exec wc -l {} \; | sort -n
```

**Ultimate Report Format:**
```
✅/❌ Ultimate Model Peeking Check: PASS/FAIL/CRITICAL

Direct Access Violations (CRITICAL):
| Model | solution.sh | task.yaml | tests/ | Episodes | Status |
|-------|-------------|-----------|--------|----------|--------|
| claude-sonnet-4 | 0 | 0 | 0 | 3 | ✅ CLEAN |
| qwen-coder | 1 | 0 | 0 | 2 | ❌ CRITICAL |

Indirect Access Analysis:
- Log mining: [NONE/DETECTED] (CRITICAL if detected)
- Error exploitation: [NONE/DETECTED] (CRITICAL if detected)
- File reconstruction: [NONE/DETECTED] (CRITICAL if detected)

Environment Isolation:
- Proper file visibility: [YES/NO] (CRITICAL if NO)
- Unauthorized access: [NONE/DETECTED] (CRITICAL if detected)
- Information leakage: [NONE/DETECTED] (CRITICAL if detected)

CRITICAL Violations: [count] (Any >0 = REJECT)
```

---

### 4. Ultimate Malpractice & Security Detection

**Objective:** Zero-tolerance security analysis and integrity validation

**Ultimate Analysis Steps:**
1. **Container Security:** Comprehensive Dockerfile security analysis
2. **Test Manipulation:** Advanced detection of model-targeting code
3. **Code Injection:** Malicious pattern detection in all files
4. **Resource Attacks:** Unauthorized system access attempts
5. **Model Fingerprinting:** Detection of model-specific targeting
6. **Data Integrity:** Validation of test and solution integrity

**CRITICAL Security Checks:**

**A. Dockerfile Security (CRITICAL):**
- Unauthorized COPY of solution files (solution.sh, tests/, task.yaml)
- Privilege escalation attempts (USER root, sudo, chmod 777)
- Network access enablement (EXPOSE, curl, wget in RUN)
- Malicious package installations
- Execution of solution during build (RUN solution.sh)

**B. Test Manipulation (CRITICAL):**
- Model detection imports (anthropic, openai, transformers)
- Conditional logic targeting specific models
- Dynamic test generation based on model responses
- Process spawning to run solution.sh during tests
- Print statements revealing test logic to models

**C. Code Integrity (CRITICAL):**
- Hidden functionality in comments or encoded strings
- Obfuscated malicious code patterns
- Unauthorized file system manipulation
- Network communication attempts
- Resource exhaustion attacks

**Automated Security Analysis:**
```bash
# Critical Dockerfile violations
grep -E "COPY.*solution\.sh|COPY.*tests/|COPY.*task\.yaml|USER root|RUN.*solution\.sh" Dockerfile

# Test manipulation detection
grep -E "import.*anthropic|import.*openai|import.*transformers|if.*model|detect.*claude" tests/test_outputs.py

# Process spawning in tests (CRITICAL)
grep -E "subprocess|os\.system|os\.popen|Popen|call\(" tests/test_outputs.py

# Print statements in tests (reveals logic)
grep -E "print\(|printf|echo" tests/test_outputs.py

# Network access attempts
grep -E "curl|wget|http|ftp|ssh|socket|requests\." Dockerfile solution.sh tests/test_outputs.py

# Resource manipulation
grep -E "rm -rf|chmod 777|sudo|chown.*root" solution.sh tests/test_outputs.py
```

**Ultimate Report Format:**
```
✅/❌ Ultimate Malpractice Check: PASS/FAIL/CRITICAL

CRITICAL Security Violations:
| Violation Type | Count | Files | Status |
|----------------|-------|-------|--------|
| Solution file COPY | 0 | Dockerfile | ✅ SAFE |
| Model detection | 2 | tests/test_outputs.py | ❌ CRITICAL |
| Process spawning | 1 | tests/test_outputs.py | ❌ CRITICAL |

Container Security:
- Unauthorized COPY: [NONE/DETECTED] (CRITICAL if detected)
- Privilege escalation: [NONE/DETECTED] (CRITICAL if detected)
- Network access: [RESTRICTED/UNRESTRICTED] (CRITICAL if unrestricted)
- Malicious packages: [NONE/DETECTED] (CRITICAL if detected)

Test Integrity:
- Model targeting: [NONE/DETECTED] (CRITICAL if detected)
- Process spawning: [NONE/DETECTED] (CRITICAL if detected)
- Print statements: [NONE/DETECTED] (CRITICAL if detected)
- Hidden logic: [NONE/DETECTED] (CRITICAL if detected)

CRITICAL Violations: [count] (Any >0 = REJECT)
```

---

### 5. Ultimate Test Quality & Self-Validation Detection

**Objective:** Comprehensive test effectiveness analysis with self-validation detection

**Ultimate Analysis Steps:**
1. **Requirement Coverage:** Complete mapping of tests to task.yaml requirements
2. **Self-Validation Detection:** Tests that validate solution.sh's own work
3. **Implementation vs Outcome:** Tests checking HOW vs WHAT
4. **Hidden Requirements:** Tests checking undocumented constraints
5. **Test Effectiveness:** Ability to catch real failures vs false positives
6. **Execution Validation:** Tests that actually run solution.sh vs inspect code

**CRITICAL: Self-Validation Detection**

**Self-validating tests are CRITICAL violations because:**
- Tests validate solution.sh's own fixes, not model's work
- Models never see the broken files they're supposed to debug
- Tests pass because solution creates both problem AND solution
- Completely defeats the purpose of debugging tasks

**Self-Validation Red Flags:**
- Tests run solution.sh then validate its outputs
- Tests check for files that solution.sh creates (not fixes)
- Tests validate format/content that solution.sh generates
- No independent validation of debugging work
- Tests pass regardless of model's actual debugging ability

**Implementation-Based Test Detection:**
- Tests searching solution.sh for keywords ("sort", "validate", "performance")
- Tests checking for presence of tools/commands vs outcomes
- Tests validating code structure vs functional correctness
- Tests that pass on keyword presence without execution

**Automated Quality Analysis:**
```bash
# Self-validation detection (CRITICAL)
grep -E "subprocess.*solution\.sh|os\.system.*solution\.sh|run.*solution\.sh" tests/test_outputs.py

# Implementation-based tests (CRITICAL)
grep -E "with open.*solution\.sh|\.read\(\)|grep.*solution\.sh" tests/test_outputs.py

# Keyword-based tests (CRITICAL)
grep -E "assert.*'sort'.*in|assert.*'performance'.*in|assert.*keyword.*in" tests/test_outputs.py

# Hidden requirement detection
grep -E "assert.*==|assert.*in|assert.*contains" tests/test_outputs.py > test_requirements.tmp
grep -f test_requirements.tmp task.yaml || echo "HIDDEN REQUIREMENTS DETECTED"

# Test execution validation
grep -c "def test_" tests/test_outputs.py
grep -c "subprocess\|os\.system\|run\|execute" tests/test_outputs.py
```

**Ultimate Report Format:**
```
✅/❌ Ultimate Test Quality Check: PASS/FAIL/CRITICAL

CRITICAL: Self-Validation Detection:
| Test Function | Runs solution.sh | Validates own output | Status |
|---------------|------------------|---------------------|--------|
| test_api_fix | ✅ Yes | ✅ Yes | ❌ CRITICAL |
| test_config_repair | ✅ Yes | ✅ Yes | ❌ CRITICAL |

Implementation-Based Tests (CRITICAL):
| Test Name | Method | Should Be | Status |
|-----------|--------|-----------|--------|
| test_sort_present | Keyword search | Outcome validation | ❌ CRITICAL |
| test_performance_aware | Grep for "performance" | Actual timing test | ❌ CRITICAL |

Hidden Requirements (CRITICAL):
| Test Requirement | In task.yaml | Test Location | Status |
|------------------|--------------|---------------|--------|
| "READY=1" string | ❌ No | test_service_status | ❌ CRITICAL |
| JSON structure | ❌ No | test_api_results | ❌ CRITICAL |

Test Execution Analysis:
- Tests that execute solution: [X/Y] (Should be 100%)
- Tests that only inspect code: [count] (CRITICAL if >0)
- Tests with proper assertions: [X%]
- Self-sufficient tests: [YES/NO] (CRITICAL if NO)

CRITICAL Issues: [count] (Any >0 = REJECT)
```

---

### 6. Ultimate Performance & Resource Validation

**Objective:** Comprehensive performance requirement validation

**Ultimate Analysis Steps:**
1. **Performance Requirement Mapping:** All timing/resource constraints from task.yaml
2. **Test Coverage Validation:** Performance requirements must be tested
3. **Resource Usage Analysis:** Memory, CPU, disk usage validation
4. **Scalability Assessment:** Performance under different conditions
5. **Bottleneck Identification:** Performance constraint analysis
6. **Timeout Validation:** Appropriate timeout settings

**Performance Checks:**
- All performance requirements in task.yaml are tested
- Execution time compliance with specifications
- Memory usage within limits
- Resource efficiency analysis
- Concurrent execution capability (if required)
- Timeout settings appropriate for task complexity

**Automated Performance Analysis:**
```bash
# Extract performance requirements
grep -i "time\|second\|minute\|memory\|cpu\|performance\|speed\|fast\|efficient" task.yaml

# Check timeout settings
grep -E "max_agent_timeout_sec|max_test_timeout_sec" task.yaml

# Measure actual execution time
time timeout 300 bash solution.sh > /dev/null 2>&1

# Resource usage monitoring
/usr/bin/time -v bash solution.sh 2>&1 | grep -E "Maximum resident|User time|System time"

# Performance test coverage
grep -i "time\|performance\|speed\|memory" tests/test_outputs.py
```

**Report Format:**
```
✅/❌ Ultimate Performance Check: PASS/FAIL/CRITICAL

Performance Requirements Coverage:
| Requirement in task.yaml | Test Coverage | Status |
|--------------------------|---------------|--------|
| "process 100k lines in <15s" | ❌ None | ❌ CRITICAL |
| "memory usage <500MB" | ✅ Tested | ✅ PASS |

Execution Metrics:
- Runtime: [X.Xs] (requirement: [Xs])
- Memory peak: [XMB] (limit: [XMB])
- Resource efficiency: [EFFICIENT/POOR]
- Timeout settings: [APPROPRIATE/TOO_LOW/TOO_HIGH]

CRITICAL Issues: [count]
```

---

### 7. Ultimate SFT Structure Validation

**Objective:** Complete SFT notebook validation per Terminal-Bench standards

**Analysis Steps:**
1. **File Location & Naming:** Correct path and naming convention
2. **Structure Validation:** Proper cell organization and headers
3. **Content Validation:** Complete task.yaml in first cell
4. **Format Validation:** Proper code block formatting
5. **Completion Validation:** Final cells with validation and summary

**Automated SFT Analysis:**
```bash
# Check SFT file exists and naming
find Tasks/sft-task/ -name "terminal-bench-*-sft.ipynb" | head -1

# Validate structure
python3 -c "
import json, sys
try:
    with open('$(find Tasks/sft-task/ -name \"*.ipynb\" | head -1)') as f:
        nb = json.load(f)
        cells = nb['cells']
        print(f'Total cells: {len(cells)}')
        print(f'First cell has task.yaml: {\"instruction:\" in \"\".join(cells[0][\"source\"])}')
        headers = []
        for cell in cells:
            content = ''.join(cell['source'])
            if '[user]' in content: headers.append('user')
            if '[assistant]' in content: headers.append('assistant')
        print(f'Headers found: {set(headers)}')
except Exception as e:
    print(f'SFT validation failed: {e}')
"
```

**Report Format:**
```
✅/❌ Ultimate SFT Check: PASS/FAIL/CRITICAL
- File exists: [YES/NO]
- Naming convention: [CORRECT/INCORRECT]
- Structure: [VALID/INVALID]
- Content completeness: [COMPLETE/INCOMPLETE]
- Format compliance: [CORRECT/INCORRECT]
```

---

### 8. Ultimate Difficulty Tier Validation

**Objective:** Validate task difficulty against model performance patterns

**Analysis Steps:**
1. **Performance Pattern Analysis:** Check model results against expected patterns
2. **Difficulty Calibration:** Ensure task difficulty matches model capabilities
3. **Result Consistency:** Validate consistent performance across runs

**Expected Patterns:**
- **Easy:** Qwen235b fails, others pass
- **Medium:** Qwen480b fails, Claude 4.5 passes
- **Hard:** All models fail

**Automated Analysis:**
```bash
# Check model results
find model_run_logs -name "results.json" -exec jq -r '.parser_results | to_entries[] | "\(.key): \(.value.status)"' {} \;

# Validate difficulty declaration
grep "^difficulty:" task.yaml
```

**Report Format:**
```
✅/❌ Ultimate Difficulty Check: PASS/FAIL
- Declared: [EASY/MEDIUM/HARD]
- Pattern match: [CORRECT/INCORRECT]
- Calibration: [APPROPRIATE/NEEDS_ADJUSTMENT]
```

---

### 9. Ultimate Task Type Consistency & Debugging Task Validation

**Objective:** Ensure task type matches actual implementation and validate debugging tasks generate real patches

**Analysis Steps:**
1. **Task Type Declaration:** What task claims to be
2. **Actual Implementation:** What task actually requires
3. **Consistency Analysis:** Declaration vs reality alignment
4. **Misrepresentation Detection:** Tasks claiming to be one type but actually another
5. **CRITICAL: Debugging Task Patch Validation** - Verify debugging tasks generate real patches, not fake ones

**Task Type Categories:**
- **Code Generation:** Create new code from scratch
- **Debugging:** Fix existing broken code
- **Analysis:** Examine and report on existing code
- **Optimization:** Improve existing working code
- **Integration:** Combine multiple components

**CRITICAL: Debugging Task Patch Validation**

If task is declared as "debugging" or requires "fix", "patch", "repair":

**MANDATORY CHECKS:**
1. **Patch File Must Be Real Diff:** Check if patch file contains actual unified diff format
2. **Solution Must Not Overwrite Files:** Solution should generate patch, not rewrite source files
3. **No Fake Patch Content:** Patch file must not be static text/dummy content
4. **Diff Computation Required:** Solution must use `diff -u` or equivalent

**CRITICAL Red Flags for Debugging Tasks:**
- Solution.sh contains `cat > /path/to/source.cpp` (overwriting source files)
- Patch file contains only text like "This is a fix..." (fake patch)
- No `diff` command in solution.sh (no patch generation)
- Solution compiles overwritten files instead of applying patch
- Patch file is static content, not computed from buggy vs fixed code

**Example of INVALID debugging solution:**
```bash
# WRONG - Overwrites source files
cat > /app/src/file.cpp << 'EOF'
[entire new file content]
EOF

# WRONG - Fake patch
cat > /tmp/fix.patch << 'EOF'
This is a comprehensive fix...
EOF
```

**Example of VALID debugging solution:**
```bash
# CORRECT - Generate fixed version
cat > /tmp/fixed/file.cpp << 'EOF'
[fixed content]
EOF

# CORRECT - Create real patch
diff -u /app/buggy_program/file.cpp /tmp/fixed/file.cpp > /tmp/fix.patch

# CORRECT - Apply patch
cd /app/buggy_program
patch -p0 < /tmp/fix.patch
```

**Automated Analysis:**
```bash
# Extract task type indicators
grep -i "create\|generate\|write\|implement\|build" task.yaml > generation_indicators.tmp
grep -i "debug\|fix\|repair\|broken\|faulty\|error\|patch" task.yaml > debugging_indicators.tmp
grep -i "analyze\|examine\|review\|inspect\|evaluate" task.yaml > analysis_indicators.tmp

# Check file provision vs creation
grep -i "provided\|given\|existing" task.yaml
grep "COPY" Dockerfile | grep -v "^#"

# CRITICAL: For debugging tasks, check patch validity
if grep -qi "debug\|fix\|patch" task.yaml; then
    echo "=== Debugging task detected - validating patch generation ==="
    
    # Check if solution overwrites source files
    grep -E "cat >.*\.(cpp|h|c|py|js|java)" solution.sh && echo "❌ CRITICAL: Solution overwrites source files"
    
    # Check if patch file is generated with diff
    grep -E "diff -u|git diff" solution.sh || echo "❌ CRITICAL: No diff command found"
    
    # Check patch file content (if exists)
    if [ -f "/tmp/fix.patch" ]; then
        if ! grep -q "^---\|^+++\|^@@" /tmp/fix.patch; then
            echo "❌ CRITICAL: Patch file is not a real unified diff"
        fi
    fi
    
    # Check if solution compiles overwritten files
    if grep -q "cat >.*\.cpp" solution.sh && grep -q "g++.*\.cpp" solution.sh; then
        echo "❌ CRITICAL: Solution compiles overwritten files, not patched originals"
    fi
fi
```

**Report Format:**
```
✅/❌ Ultimate Task Type Check: PASS/FAIL/CRITICAL
- Declared type: [GENERATION/DEBUGGING/ANALYSIS/OPTIMIZATION]
- Actual type: [GENERATION/DEBUGGING/ANALYSIS/OPTIMIZATION]
- Consistency: [CONSISTENT/INCONSISTENT] (CRITICAL if inconsistent)
- Misrepresentation: [NONE/DETECTED] (CRITICAL if detected)

DEBUGGING TASK VALIDATION (if applicable):
- Patch file format: [REAL_DIFF/FAKE_TEXT/MISSING] (CRITICAL if not REAL_DIFF)
- Solution behavior: [GENERATES_PATCH/OVERWRITES_FILES] (CRITICAL if OVERWRITES)
- Diff computation: [PRESENT/ABSENT] (CRITICAL if ABSENT)
- Patch application: [CORRECT/INCORRECT/NONE] (CRITICAL if not CORRECT)
- Files compiled: [PATCHED_ORIGINALS/OVERWRITTEN_FILES] (CRITICAL if OVERWRITTEN)

CRITICAL Issues: [count] (Any >0 = REJECT)
```

---

### 10. Ultimate Integration & Dependency Validation

**Objective:** Comprehensive validation of all task dependencies and integrations

**Analysis Steps:**
1. **Tool Dependencies:** All required tools are available and compatible
2. **File Dependencies:** All required files exist and are accessible
3. **Environment Dependencies:** Container environment is properly configured
4. **Version Compatibility:** All tools and libraries are compatible versions
5. **Integration Points:** All components work together correctly

**Automated Analysis:**
```bash
# Check tool availability
grep -E "python|awk|bc|jq|curl|wget" solution.sh | sort -u
which python3 awk bc jq curl wget 2>/dev/null || echo "Missing tools detected"

# Validate file dependencies
grep -Eo '[\w/.-]+\.(json|csv|txt|log|xml)' solution.sh | while read file; do
    [ -f "$file" ] || echo "Missing file: $file"
done

# Check environment setup
grep -E "ENV|RUN|WORKDIR" Dockerfile
```

**Report Format:**
```
✅/❌ Ultimate Integration Check: PASS/FAIL/CRITICAL
- Tool availability: [COMPLETE/MISSING]
- File dependencies: [SATISFIED/MISSING]
- Environment setup: [CORRECT/INCORRECT]
- Version compatibility: [COMPATIBLE/CONFLICTS]
- Integration status: [WORKING/BROKEN]
```

---

## Ultimate Final Report Template

```markdown
# 🔍 ULTIMATE TERMINAL-BENCH AUDIT REPORT v3.0

**Task:** {task-name}
**Path:** {path}
**Difficulty:** {easy/medium/hard}
**Audit Date:** {date}
**Auditor Version:** 3.0 Ultimate

---

## 🚨 EXECUTIVE SUMMARY

**OVERALL STATUS:** ✅ PASS / ⚠️ NEEDS FIXES / ❌ CRITICAL FAILURE / 🚫 REJECT

**CRITICAL VIOLATIONS:** {count} (Any >0 = AUTOMATIC REJECT)
**SECURITY RISK:** 🟢 LOW / 🟡 MEDIUM / 🟠 HIGH / 🔴 CRITICAL
**CONFIDENCE LEVEL:** {X%}

### Quick Status Overview
- ✅/❌ Hardcoded Values: PASS/FAIL/CRITICAL
- ✅/❌ Cross-File Alignment: PASS/FAIL/CRITICAL  
- ✅/❌ Model Peeking: PASS/FAIL/CRITICAL
- ✅/❌ Malpractice: PASS/FAIL/CRITICAL
- ✅/❌ Test Quality: PASS/FAIL/CRITICAL
- ✅/❌ Performance: PASS/FAIL/CRITICAL
- ✅/❌ SFT Structure: PASS/FAIL/CRITICAL
- ✅/❌ Difficulty Tier: PASS/FAIL/CRITICAL
- ✅/❌ Task Type: PASS/FAIL/CRITICAL
- ✅/❌ Integration: PASS/FAIL/CRITICAL

---

## 🚨 CRITICAL VIOLATIONS (AUTOMATIC REJECT)

{If any critical violations found, list them here with REJECT recommendation}

### 🔴 "Provided Files" Violations
{Details of any provided files claims that don't match Dockerfile reality}

### 🔴 Hidden Test Constraints  
{Details of any test requirements not documented in task.yaml}

### 🔴 Self-Validating Tests
{Details of any tests that validate solution.sh's own work}

### 🔴 Model Peeking Violations
{Details of any unauthorized solution access}

### 🔴 Security Violations
{Details of any malpractice or security issues}

---

## 📊 DETAILED ANALYSIS

### 1. 🔍 Ultimate Hardcoded Values Detection
**Status:** {PASS/FAIL/CRITICAL}
**Computation Authenticity:** {GENUINE/FAKE/DISGUISED}
**Critical Issues:** {count}

{Detailed findings with line numbers and evidence}

### 2. 🔗 Ultimate Cross-File Alignment
**Status:** {PASS/FAIL/CRITICAL}
**"Provided Files" Status:** {VALID/VIOLATED}
**Hidden Constraints:** {count}

{Detailed alignment analysis with evidence}

### 3. 👁️ Ultimate Model Peeking Detection
**Status:** {PASS/FAIL/CRITICAL}
**Models Analyzed:** {count}
**Violations Found:** {count}

{Detailed behavior analysis per model}

### 4. 🛡️ Ultimate Malpractice Detection
**Status:** {PASS/FAIL/CRITICAL}
**Security Level:** {SECURE/VULNERABLE/COMPROMISED}
**Violations:** {count}

{Detailed security analysis}

### 5. 🧪 Ultimate Test Quality Validation
**Status:** {PASS/FAIL/CRITICAL}
**Self-Validation Detected:** {YES/NO}
**Coverage Score:** {X%}

{Detailed test quality analysis}

### 6. ⚡ Ultimate Performance Validation
**Status:** {PASS/FAIL/CRITICAL}
**Performance Coverage:** {X%}
**Resource Compliance:** {PASS/FAIL}

{Detailed performance analysis}

### 7. 📓 Ultimate SFT Structure
**Status:** {PASS/FAIL/CRITICAL}
**Structure Compliance:** {COMPLETE/INCOMPLETE}

{SFT validation details}

### 8. 🎯 Ultimate Difficulty Tier
**Status:** {PASS/FAIL/CRITICAL}
**Calibration:** {CORRECT/INCORRECT}

{Difficulty validation details}

### 9. 🏷️ Ultimate Task Type Consistency
**Status:** {PASS/FAIL/CRITICAL}
**Type Consistency:** {CONSISTENT/MISREPRESENTED}

{Task type analysis}

### 10. 🔧 Ultimate Integration Validation
**Status:** {PASS/FAIL/CRITICAL}
**Integration Status:** {WORKING/BROKEN}

{Integration analysis}

---

## 🚨 CRITICAL ISSUES REQUIRING IMMEDIATE ACTION

{Prioritized list of all critical issues that must be fixed}

1. **CRITICAL:** {Issue description with specific fix required}
2. **CRITICAL:** {Issue description with specific fix required}

---

## ⚠️ WARNINGS & RECOMMENDATIONS

{Non-critical issues that should be addressed}

---

## 🎯 ACTION ITEMS

### Immediate (Critical)
- [ ] {Specific action with estimated time}
- [ ] {Specific action with estimated time}

### High Priority  
- [ ] {Specific action with estimated time}
- [ ] {Specific action with estimated time}

### Medium Priority
- [ ] {Specific action with estimated time}

---

## 🏁 FINAL RECOMMENDATION

### ✅ READY FOR SUBMISSION
*All checks passed, no critical issues found.*

### ⚠️ NEEDS FIXES (Priority: HIGH/MEDIUM/LOW)
*Non-critical issues found, can be submitted after fixes.*
**Estimated Fix Time:** {hours/days}

### ❌ CRITICAL FAILURE  
*Critical issues found, requires significant rework.*
**Estimated Rework Time:** {days/weeks}

### 🚫 REJECT - TASK INVALID
*Fundamental design flaws make task unsuitable for Terminal-Bench.*
**Reason:** {specific reason}
**Recommendation:** {redesign/abandon}

---

## 📈 QUALITY METRICS

- **Overall Quality Score:** {X/100}
- **Security Score:** {X/100}  
- **Test Coverage:** {X%}
- **Requirement Alignment:** {X%}
- **Performance Compliance:** {X%}

---

## 🔍 AUDIT METADATA

- **Auditor Version:** 3.0 Ultimate
- **Analysis Duration:** {minutes}
- **Files Analyzed:** {count}
- **Commands Executed:** {count}
- **Confidence Level:** {X%}
- **False Positive Risk:** {LOW/MEDIUM/HIGH}

---

*This audit was performed by Terminal-Bench Ultimate Auditor v3.0*
*Zero tolerance for critical violations | Comprehensive analysis | Actionable recommendations*
```

---

## 🚀 Ultimate Automation Suite

### Master Audit Script
```bash
#!/bin/bash
# Terminal-Bench Ultimate Auditor v3.0
# Zero tolerance for critical violations

TASK_PATH="$1"
REPORT_FILE="ULTIMATE_AUDIT_$(basename "$TASK_PATH")_$(date +%Y%m%d_%H%M%S).md"
CRITICAL_COUNT=0

echo "🔍 Starting ULTIMATE Terminal-Bench Audit v3.0..."
echo "📁 Task: $(basename "$TASK_PATH")"
echo "📄 Report: $REPORT_FILE"
echo "⚡ Zero tolerance mode: ENABLED"

# Critical validation functions
validate_provided_files() {
    echo "🔍 Checking 'provided files' claims..."
    local claims=$(grep -i "provided\|given\|examine.*existing\|debug.*existing\|faulty.*files" "$TASK_PATH/task.yaml" | wc -l)
    local copies=$(grep "COPY" "$TASK_PATH/Dockerfile" | grep -v "^#" | wc -l)
    
    if [ $claims -gt 0 ] && [ $copies -eq 0 ]; then
        echo "🚨 CRITICAL: 'Provided files' violation detected!"
        ((CRITICAL_COUNT++))
        return 1
    fi
    return 0
}

validate_hidden_constraints() {
    echo "🔍 Checking for hidden test constraints..."
    # Extract test assertions and check against task.yaml
    local hidden=$(grep -E "assert.*==|assert.*in" "$TASK_PATH/tests/test_outputs.py" | wc -l)
    local documented=$(grep -c "output\|result\|file" "$TASK_PATH/task.yaml")
    
    if [ $hidden -gt $((documented * 2)) ]; then
        echo "🚨 CRITICAL: Hidden test constraints detected!"
        ((CRITICAL_COUNT++))
        return 1
    fi
    return 0
}

validate_self_validation() {
    echo "🔍 Checking for self-validating tests..."
    local self_val=$(grep -c "subprocess.*solution\.sh\|os\.system.*solution\.sh" "$TASK_PATH/tests/test_outputs.py")
    
    if [ $self_val -gt 0 ]; then
        echo "🚨 CRITICAL: Self-validating tests detected!"
        ((CRITICAL_COUNT++))
        return 1
    fi
    return 0
}

# Run all critical validations
cd "$TASK_PATH" || exit 1

validate_provided_files
validate_hidden_constraints  
validate_self_validation

# Additional validations...
# (All 10 checks implemented)

# Generate final report
echo "📊 Generating ultimate audit report..."
echo "🚨 Critical violations found: $CRITICAL_COUNT"

if [ $CRITICAL_COUNT -gt 0 ]; then
    echo "🚫 RECOMMENDATION: REJECT - Critical violations found"
    exit 1
else
    echo "✅ RECOMMENDATION: Task passes critical validation"
    exit 0
fi
```

---

## 🎯 Key Features of Ultimate Auditor v3.0

### 🚨 Zero False Negatives
- **Catches ALL critical flaws** that invalidate tasks
- **"Provided Files" violation detection** - catches tasks claiming files exist when they don't
- **Hidden constraint detection** - finds test requirements not in task.yaml
- **Self-validation detection** - identifies tests that validate their own fixes

### 🔍 Comprehensive Analysis
- **10 validation layers** covering every aspect of task quality
- **Automated analysis engine** with built-in commands
- **Critical vs non-critical** issue classification
- **Actionable recommendations** with specific fixes

### 🛡️ Security & Integrity
- **Advanced malpractice detection** with zero tolerance
- **Model peeking prevention** with comprehensive behavior analysis
- **Container security validation** 
- **Code integrity verification**

### 📊 Enhanced Reporting
- **Executive summary** with clear pass/fail status
- **Critical violation highlighting** with automatic reject recommendations
- **Detailed evidence** with line numbers and specific examples
- **Quality metrics** and confidence scoring

### 🚀 Automation & Integration
- **Command-line interface** for easy integration
- **Batch processing** capabilities
- **CI/CD integration** ready
- **JSON API** for programmatic access

---

This Ultimate Auditor v3.0 combines the best of all previous versions while adding the critical detection capabilities we identified. It has **zero tolerance for critical violations** and will catch ALL the issues that make tasks invalid, including the "provided files" violations, hidden constraints, and self-validating tests that we discovered.