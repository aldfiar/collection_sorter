---
allowed-tools: Task, Read, Write, Edit, Bash(mkdir:*), Bash(ls:*), Bash(find:*), Bash(git:*), Bash(cat:*), Bash(grep:*), AskUserQuestion
argument-hint: "<error-folder-path> | <stacktrace-text> | <error-message>"
description: "Debug and fix bugs with error analysis, branch management, testing, and documentation updates"
---

# Bug Fix

Complete debugging and bug fix workflow with specialized agents: $ARGUMENTS

## Overview

This command orchestrates a complete bug fix lifecycle through specialized agents working sequentially:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    BUG FIX WORKFLOW                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌────────┐    ┌──────────┐    ┌─────────┐    ┌────────┐  │
│  │   1     │    │    2       │    │    3    │    │   4     │  │
│  │   Step   │───▶│   Step    │───▶│   Step  │───▶│  Step    │  │
│  │          │    │            │    │        │    │         │          │  │
│  │error-   │    │ general-  │    │git     │    │senior   │  │
│  │resolver  │    │purpose    │    │create  │    │frontend/│  │
│  │          │    │agent      │    │branch  │    │backend  │  │
│  └────────┘    └──────────┘    └─────────┘    └────────┘  │
│                                                                     │
│  ┌────────┐    ┌──────────┐    ┌─────────┐    ┌────────┐  │
│  │   5     │    │    6       │    │    7    │    │   8     │  │
│  │   Step   │───▶│   Step    │───▶│   Step  │───▶│  Step    │  │
│  │          │    │            │    │        │    │         │          │  │
│  │test-    │    │test-     │    │Bash    │    │general  │  │
│  │generator │    │automator  │    │update  │    │purpose │  │
│  │          │    │agent      │    │docs    │    │check    │  │
│  └────────┘    └──────────┘    └─────────┘    └────────┘  │
│                                                                     │
│  ┌────────┐    ┌──────────┐                                     │
│  │   9     │    │   10      │                                     │
│  │   Step   │───▶│   Step    │─────────────────────────────────────┘│
│  │          │    │            │                                     │
│  │diagram-  │    │git        │                                     │
│  │architect/│    │commit      │                                     │
│  │api-doc   │    │            │                                     │
│  └────────┘    └──────────┘                                     │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Step 1: Parse Input Type

Parse `$ARGUMENTS` to determine input type and extract relevant information.

```bash
INPUT="$ARGUMENTS"

# Determine input type
if [ -d "$INPUT" ]; then
    INPUT_TYPE="folder"
    ERROR_FOLDER="$INPUT"
    echo "Input type: Error folder"
    echo "Folder: $ERROR_FOLDER"
elif echo "$INPUT" | grep -q "at "; then
    INPUT_TYPE="stacktrace"
    STACKTRACE="$INPUT"
    echo "Input type: Stack trace"
    echo "Stacktrace length: $(echo "$STACKTRACE" | wc -c) chars"
else
    INPUT_TYPE="message"
    ERROR_MESSAGE="$INPUT"
    echo "Input type: Error message"
    echo "Message length: $(echo "$ERROR_MESSAGE" | wc -w) words"
fi
```

### Input Type Summary:
| Input Type | Description | Example |
|-----------|-------------|---------|
| folder | Path to directory containing error logs | `logs/error-2025-01-15` |
| stacktrace | Complete stacktrace text | `TypeError: Cannot read... at UserService...` |
| message | Plain error description | `Login fails with invalid credentials` |

---

## Step 2: Analyze Error with error-resolver

**AGENT TASK: error-resolver**

**WORKER OUTPUT FROM STEP 1:**
- Input type: [folder|stacktrace|message]
- Error data: [folder path, stacktrace, or message]

**ANALYSIS REQUEST:**
```
Analyze the error input and extract key bug information.

**Input Analysis:**
1. If input is FOLDER:
   - Find all log files (.log, .txt, stderr, stdout)
   - Extract error messages, stack traces, context
   - Identify source file, line number, error type

2. If input is STACKTRACE:
   - Parse complete stack trace
   - Identify root cause, source location, error type

3. If input is MESSAGE:
   - Analyze error description
   - Identify likely causes and affected components

**REQUIRED OUTPUT (use this exact format):**
```
BUG_TYPE: [error_type]
SEVERITY: [critical|high|medium|low]
AFFECTED_FILE: [file_path]
LINE_NUMBER: [line_number]
FUNCTION_METHOD: [function_name]
ERROR_SUMMARY: [concise error summary]
ROOT_CAUSE: [what caused the error]
CONTEXT: [additional context]
POTENTIAL_FIXES: [semicolon-separated list]
AFFECTED_COMPONENTS: [semicolon-separated list]
REPRODUCIBLE: [yes|no]
IS_REGRESSION: [yes|no]
ENVIRONMENT_SPECIFIC: [yes|no]
RELATED_ERRORS: [semicolon-separated list]
TEST_COVERAGE_GAPS: [semicolon-separated list]
```

**ADDITIONAL ANALYSIS:**
- Is this a regression? (did it work before?)
- Is this environment-specific? (dev/staging/prod)
- Are there related errors in logs?
- What tests would catch this bug?
- Are there similar patterns in codebase?
```

**AGENT OUTPUT FEEDS TO STEP 3:**
- All variables listed above for bug documentation creation
- Analysis for similar bug search

---

## Step 3: Check/Create Bug Documentation

**WORKER OUTPUT FROM STEP 2:**
- BUG_TYPE, SEVERITY, AFFECTED_FILE, etc.
- ROOT_CAUSE, CONTEXT, AFFECTED_COMPONENTS

### Extract Bug ID:
```bash
BUG_ID="${BUG_TYPE}-${AFFECTED_FILE##*/}-line-${LINE_NUMBER}"
BUG_ID=$(echo "$BUG_ID" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]//g')
BUG_DOCS_BASE="docs/bugs"
BUG_FOLDER="$BUG_DOCS_BASE/$BUG_ID"
BUG_DESC="$BUG_FOLDER/README.md"
BUG_TODO="$BUG_FOLDER/todo.md"
```

### Check for Similar Bugs:
```bash
if [ -d "$BUG_DOCS_BASE" ]; then
    SIMILAR_BUGS=$(find "$BUG_DOCS_BASE" -name "README.md" -exec grep -l "${AFFECTED_FILE##*/}\|${BUG_TYPE}" {} \; 2>/dev/null)

    if [ -n "$SIMILAR_BUGS" ]; then
        echo "Similar bugs found:"
        echo "$SIMILAR_BUGS"
    else
        echo "No similar bugs found"
    fi
else
    echo "No bugs directory exists - will create new"
fi
```

---

## Step 4: Handle Bug Documentation

### A. If Similar Bugs Exist:

**AGENT TASK: general-purpose**

**WORKER OUTPUT FROM STEP 3:**
- Similar bug folders: [list or "none"]

**REQUEST:**
```
Similar bugs exist for this error. Update existing bug documentation.

**SIMILAR BUGS FOUND:** [from Step 3]

**NEW BUG INFORMATION:**
[All variables from error-resolver output]

**TASK:**
1. Read each similar bug's README.md
2. Determine if this is:
   - **Recurrence**: Same bug happening again (update existing)
   - **Related**: Different but related bug (create new, link to existing)
   - **New**: Completely unrelated bug (create new)

3. If UPDATING EXISTING:
   - Add new occurrence entry with timestamp
   - Update severity if new occurrence is higher
   - Add new context/symptoms
   - Update status if needed

4. If CREATING NEW:
   - Create new bug folder (will be done by bash)
   - Link to related bugs in README
   - Document why this is different
   - Reference original bugs for context

**OUTPUT:**
- Decision made (recur/update/new)
- List of bug folders affected
- Cross-reference notes to add
```

**AGENT OUTPUT FEEDS TO STEP 5 (bash):**
- Decision: update existing or create new
- Cross-reference information

### B. If No Similar Bugs (Create New):

```bash
# Create bug folder
mkdir -p "$BUG_FOLDER"

# Create README.md with full bug description
cat > "$BUG_DESC" << BUGEOF
# Bug: $BUG_ID

## Summary
$ERROR_SUMMARY

## Type
**Type:** $BUG_TYPE
**Severity:** $SEVERITY
**Reproducible:** $REPRODUCIBLE
**Regression:** $IS_REGRESSION

## Affected Components
$AFFECTED_COMPONENTS

## Location
- **File:** $AFFECTED_FILE
- **Line:** $LINE_NUMBER
- **Function:** $FUNCTION_METHOD

## Root Cause
$ROOT_CAUSE

## Context
$CONTEXT

## Potential Fixes
$POTENTIAL_FIXES

## Related Bugs
[List any cross-references from agent]

## History
| Date | Occurrence | Notes | Fixed By |
|------|-----------|-------|----------|
| $(date +%Y-%m-%d) | Initial report | - |

## Status
**Status:** Analyzed - Ready for fix assignment
**Assigned:** Unassigned
**Priority:** Based on severity

---

**Reported by:** Claude Code Bug Fix Workflow
**Created:** $(date +%Y-%m-%d %H:%M:%S)
BUGEOF

# Create todo.md with fix workflow
cat > "$BUG_TODO" << TODOEOF
# Bug Fix TODO: $BUG_ID

## Current State
**Status:** Analyzed - Ready for fix assignment
**Branch:** Not created
**Fix Applied:** No

## Fix Workflow

### Phase 1: Analysis [COMPLETED]
- [x] Error analyzed by error-resolver
- [x] Root cause identified
- [x] Affected components documented
- [x] Similar bugs checked

### Phase 2: Branch Creation [PENDING]
- [ ] Determine branch type (bugfix or feature-branch)
- [ ] Create appropriate branch
- [ ] Update bug documentation with branch name

### Phase 3: Fix Implementation [PENDING]
- [ ] Assign to appropriate developer agent
- [ ] Implement fix
- [ ] Verify fix addresses root cause
- [ ] Update bug documentation with fix details

### Phase 4: Testing [PENDING]
- [ ] Generate/update tests for fix
- [ ] Run test suite
- [ ] Verify all tests pass
- [ ] Update bug documentation with test results

### Phase 5: Documentation Updates [PENDING]
- [ ] Update bug documentation with fix status
- [ ] Update diagrams/API if affected
- [ ] Mark bug as resolved

---

## Fix Details
*To be filled during implementation*

## Test Results
*To be filled during testing*

## Resolution
*To be filled when bug is resolved*
TODOEOF

echo "New bug documentation created at: $BUG_FOLDER"
```

---

## Step 5: Create Bugfix Branch

**WORKER OUTPUT FROM STEP 4:**
- Bug folder created
- Bug TODO path

### Determine Current Branch:
```bash
CURRENT_BRANCH=$(git branch --show-current)
IS_MASTER=$([ "$CURRENT_BRANCH" = "main" ] || [ "$CURRENT_BRANCH" = "master" ])
IS_FEATURE=$([ "$CURRENT_BRANCH" = feature/* ] || echo "$CURRENT_BRANCH" | grep -q "^feature/")
```

### Branch Creation Strategy:

**IF on master/main:**
```bash
BRANCH_NAME="bugfix/$BUG_ID"

if git show-ref --verify --quiet "refs/heads/$BRANCH_NAME" 2>/dev/null; then
    git checkout "$BRANCH_NAME"
else
    git checkout -b "$BRANCH_NAME"
fi

echo "Created bugfix branch: $BRANCH_NAME"
```

**IF on feature branch:**
```bash
BRANCH_NAME="$CURRENT_BRANCH"

echo "Using existing feature branch: $BRANCH_NAME"
echo "Fix will be applied in feature branch context"
```

### Update Bug TODO:
```bash
# Mark Phase 2 as completed
sed -i "s/\[ \]\?\[ \] Phase 2: Branch Creation \[PENDING\]/[x] Phase 2: Branch Creation [COMPLETED]/" "$BUG_TODO"

# Update branch information
if [ "$IS_MASTER" = "true" ]; then
    sed -i "s/\*\*Branch:\* Not created/**Branch:** $BRANCH_NAME/" "$BUG_TODO"
else
    echo "- Fix applied in feature branch: $BRANCH_NAME" >> "$BUG_TODO"
fi
```

**OUTPUT FEEDS TO STEP 6:**
- Branch name created/used
- Bug TODO updated

---

## Step 6: Determine Application Type

**AGENT TASK: general-purpose**

**WORKER OUTPUT FROM STEP 5:**
- Bug ID, bug folder, affected file, affected components
- Branch name

**REQUEST:**
```
Analyze the codebase to determine application type for appropriate developer assignment.

**BUG INFORMATION:**
- Bug ID: $BUG_ID
- Affected File: $AFFECTED_FILE
- Affected Components: $AFFECTED_COMPONENTS
- Root Cause: $ROOT_CAUSE
- Branch: $BRANCH_NAME

**TASK:**
1. Read the affected file(s)
2. Analyze project structure and dependencies
3. Determine application type:
   - **Frontend**: React, Vue, Angular, UI components
   - **Backend**: API, services, database operations
   - **Full-stack**: Both frontend and backend affected
4. Identify primary framework/language
5. Recommend appropriate developer agent

**REQUIRED OUTPUT:**
```
APPLICATION_TYPE: [frontend|backend|fullstack]
RECOMMENDED_DEVELOPER: [senior-frontend|senior-backend|both]
FRAMEWORK: [detected framework]
TECH_STACK: [key technologies used]
```
```

**OUTPUT FEEDS TO STEP 7:**
- Application type determination
- Recommended developer(s)

---

## Step 7: Implement Fix

### 7A. For Frontend Bugs:

**AGENT TASK: senior-frontend**

**WORKER OUTPUT FROM STEP 6:**
- APPLICATION_TYPE: frontend
- FRAMEWORK, TECH_STACK

**ALL BUG DATA:** [from previous steps]

**REQUEST:**
```
Implement a fix for the reported bug in a frontend application.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Bug Folder: $BUG_FOLDER
- Affected File: $AFFECTED_FILE
- Line Number: $LINE_NUMBER
- Function: $FUNCTION_METHOD
- Root Cause: $ROOT_CAUSE
- Error Summary: $ERROR_SUMMARY
- Framework: $FRAMEWORK

**IMPLEMENTATION TASK:**
1. Read the affected file and surrounding code
2. Understand the component/state involved
3. Implement the minimal fix that:
   - Addresses the root cause directly
   - Doesn't introduce new issues
   - Follows framework best practices
4. Follow project conventions:
   - Component structure and organization
   - State management patterns
   - Type safety (TypeScript/PropTypes)
   - Error handling and user feedback
5. Add clear inline comments explaining:
   - What the bug was
   - Why the fix works
   - Any edge cases considered
6. Update bug TODO with fix details

**UPDATE BUG TODO WITH:**
- Add to "## Fix Details" section:
  * Description of fix applied
  * Files modified
  * Code snippets or diff summary
  * Why this addresses root cause
```

**OUTPUT FEEDS TO STEP 8:**
- Fix implemented
- Bug TODO updated with fix details
- Files modified

### 7B. For Backend Bugs:

**AGENT TASK: senior-backend**

**WORKER OUTPUT FROM STEP 6:**
- APPLICATION_TYPE: backend
- FRAMEWORK, TECH_STACK

**ALL BUG DATA:** [from previous steps]

**REQUEST:**
```
Implement a fix for the reported bug in a backend application.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Bug Folder: $BUG_FOLDER
- Affected File: $AFFECTED_FILE
- Line Number: $LINE_NUMBER
- Function: $FUNCTION_METHOD
- Root Cause: $ROOT_CAUSE
- Error Summary: $ERROR_SUMMARY
- Framework: $FRAMEWORK

**IMPLEMENTATION TASK:**
1. Read the affected file and surrounding code
2. Understand the service/controller involved
3. Implement the minimal fix that:
   - Addresses the root cause directly
   - Maintains API contracts
   - Doesn't break existing integrations
4. Follow project conventions:
   - API design and HTTP semantics
   - Database operations (parameterized queries)
   - Error handling and logging
   - Security best practices
5. Add clear inline comments explaining:
   - What the bug was
   - Why the fix works
   - Any edge cases considered
6. Update bug TODO with fix details
7. Note any database migrations if applicable

**UPDATE BUG TODO WITH:**
- Add to "## Fix Details" section:
  * Description of fix applied
  * Files modified
  * Database migrations if any
  * API changes if any
  * Why this addresses root cause
```

**OUTPUT FEEDS TO STEP 8:**
- Fix implemented
- Bug TODO updated with fix details
- Files modified

### 7C. For Full-Stack Bugs:

**AGENT TASK: senior-backend** (first)

**WORKER OUTPUT FROM STEP 6:**
- APPLICATION_TYPE: fullstack

**REQUEST:**
```
Implement the backend portion of a full-stack bug fix.

**BUG CONTEXT:** [all bug data from previous steps]

**BACKEND IMPLEMENTATION TASK:**
1. Fix backend issues first (API, database, services)
2. Ensure backend contracts remain consistent
3. Document any API changes for frontend
4. Update bug TODO with backend fix details
```

**THEN AGENT TASK: senior-frontend**

**WORKER OUTPUT FROM BACKEND STEP:**
- Backend fix completed
- API changes documented

**REQUEST:**
```
Implement the frontend portion of a full-stack bug fix.

**BUG CONTEXT:** [all bug data from previous steps]
**BACKEND CONTEXT:** Backend already fixed with these API changes: [from backend]

**FRONTEND IMPLEMENTATION TASK:**
1. Fix frontend issues consuming the affected backend
2. Ensure frontend-backend integration works correctly
3. Update state/components for API changes
4. Update bug TODO with frontend fix details
```

**OUTPUT FEEDS TO STEP 8:**
- Both fixes implemented
- Bug TODO updated with all fix details
- Files modified (frontend and backend)

---

## Step 8: Generate Tests for Fix

**AGENT TASK: test-generator**

**WORKER OUTPUT FROM STEP 7:**
- Bug ID, bug folder
- Fix details from bug TODO
- Affected components
- Files modified

**REQUEST:**
```
Generate a focused test to validate the bug fix.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Bug Folder: $BUG_FOLDER
- Affected Components: $AFFECTED_COMPONENTS
- Fix Details: [from bug TODO ## Fix Details]

**TEST GENERATION TASK:**

1. **FIND EXISTING TESTS:**
   - Search for tests related to affected components
   - Check test directories for matching files
   - Identify which tests cover the buggy functionality
   - List all test files found with paths

2. **REMOVE INVALID TESTS:**
   - Identify tests that are no longer valid after the fix
   - Document why each test is invalid
   - List tests to remove with reasons

3. **CREATE NEW VALIDATION TEST:**
   - Create a single, focused test that:
     * Reproduces the original bug (fails before fix, passes after)
     * Validates the fix works correctly
     * Covers the specific edge case that caused the bug
     * Is named clearly: test[BugName]IsFixed or similar
     * Includes assertions for expected behavior
     * Tests the fix doesn't introduce regressions

4. **TEST REQUIREMENTS:**
   - Test must be reproducible (can run independently)
   - Test must clearly indicate what it validates
   - Test must be fast and focused
   - Test must follow project testing conventions
   - Test must be added to appropriate test suite

**OUTPUT LOCATION:**
- New/updated test files in appropriate locations
- Document in bug TODO under "## Test Results"

**REQUIRED OUTPUT:**
```
EXISTING_TESTS_FOUND: [semicolon-separated paths]
TESTS_REMOVED: [semicolon-separated paths with reasons]
NEW_TEST_FILE: [path to new test]
NEW_TEST_NAME: [test function name]
VALIDATION_DESCRITION: [how test validates fix]
```
```

**OUTPUT FEEDS TO STEP 9:**
- List of existing/affected tests
- New test file created
- Validation description

---

## Step 9: Run and Validate Tests

**AGENT TASK: test-automator**

**WORKER OUTPUT FROM STEP 8:**
- New test file: [path]
- Existing tests: [list]
- Tests removed: [list]

**REQUEST:**
```
Execute the test suite for the affected module and validate all tests pass.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Bug Folder: $BUG_FOLDER
- Affected Components: $AFFECTED_COMPONENTS
- New Test: [from Step 8]
- Tests Removed: [from Step 8]

**TESTING TASK:**

1. **IDENTIFY TEST SUITE:**
   - Find the test suite for affected components
   - Identify the test framework (Jest, Vitest, Pytest, etc.)
   - Locate the new validation test

2. **RUN AFFECTED TESTS:**
   - Run only tests related to affected components
   - Run the new validation test
   - Capture verbose output
   - Generate coverage report

3. **VALIDATE RESULTS:**
   - All affected tests must pass
   - The new validation test must pass
   - No new regressions in other tests
   - Coverage meets or exceeds previous level

4. **GENERATE TEST REPORT:**
   - Total tests run
   - Tests passed/failed/skipped
   - Coverage for affected components
   - Any warnings or issues
   - Detailed results for each test

**UPDATE BUG TODO WITH:**
```
## Test Results
**Test Run Date:** [timestamp]
**Test Framework:** [name]

### Summary
- Total Tests Run: [N]
- Tests Passed: [N]
- Tests Failed: [0]
- Coverage: [X]%

### New Validation Test
- Test Name: [name]
- Test File: [path]
- Status: [PASS/FAIL]
- Details: [what it validates]

### Affected Tests Tested
[Test-by-test status table]

### Coverage Analysis
[Coverage breakdown by component]

### Test Output
[Full test output if needed]
```

**REQUIRED OUTPUT:**
- All tests passing: [yes/no]
- If no: list failing tests with errors
- Coverage achieved: [percentage]
```
```

**OUTPUT FEEDS TO STEP 10:**
- All tests passing (or failing test details)
- Bug TODO updated with test results

---

## Step 10: Update Bug Documentation

### A. If Tests Passing:

**BASH ACTIONS:**
```bash
# Update bug README with fix information
cat >> "$BUG_DESC" << FIXEOF

## Fix Applied
**Date:** $(date +%Y-%m-%d)
**Branch:** $BRANCH_NAME
**Fixed By:** [senior-frontend|senior-backend]

### Changes Made
[From bug TODO Fix Details section]

### Testing
- **New Test:** [new test name]
- **All Tests Passing:** Yes
- **Coverage:** [coverage]%

### Status
**Status:** Fixed
**Resolution:** Bug has been fixed and validated

---

**Fixed by:** Claude Code Bug Fix Workflow
**Fixed on:** $(date +%Y-%m-%d %H:%M:%S)
FIXEOF

# Update bug TODO phases
sed -i "s/\[ \]\?\[ \] Phase 3: Fix Implementation \[PENDING\]/[x] Phase 3: Fix Implementation [COMPLETED]/" "$BUG_TODO"
sed -i "s/\[ \]\?\[ \] Phase 4: Testing \[PENDING\]/[x] Phase 4: Testing [COMPLETED]/" "$BUG_TODO"

echo "Bug documentation updated with fix and test results"
```

### B. If Tests Failing:

**LOOP BACK TO STEP 7 (Implement Fix)** with error details from failing tests

---

## Step 11: Check Documentation Update Needs

**AGENT TASK: general-purpose**

**WORKER OUTPUT FROM STEP 10:**
- Bug ID, affected components
- Fix details from bug TODO
- Files modified

**REQUEST:**
```
Analyze the bug fix to determine if documentation updates are needed.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Affected Components: $AFFECTED_COMPONENTS
- Fix Details: [from bug documentation]
- Files Modified: [list]

**ANALYSIS TASK:**
1. Review all files that were modified
2. Determine if the fix changes:
   - How modules interact with each other (sequence diagrams needed)
   - Public interfaces or contracts (API docs needed)
   - REST API endpoints or methods (OpenAPI docs needed)
   - Data models or schemas (model docs needed)

**REQUIRED OUTPUT:**
```
SEQUENCE_DIAGRAMS_NEEDED: [yes|no]
API_DOCUMENTATION_NEEDED: [yes|no]
AFFECTED_DIAGRAMS: [semicolon-separated list if yes]
AFFECTED_API_ENDPOINTS: [semicolon-separated list if yes]
DATA_MODEL_CHANGES: [yes|no]
```
```

**OUTPUT FEEDS TO STEP 12:**
- Documentation update needs assessment

---

## Step 12: Update Sequence Diagrams

**CONDITION:** SEQUENCE_DIAGRAMS_NEEDED = yes

**AGENT TASK: diagram-architect**

**WORKER OUTPUT FROM STEP 11:**
- Affected diagrams: [list]
- Bug fix details

**REQUEST:**
```
Update sequence diagrams to reflect the bug fix.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Affected Components: $AFFECTED_COMPONENTS
- Affected Diagrams: $AFFECTED_DIAGRAMS
- Fix Details: [how interactions changed]

**DIAGRAM UPDATE TASK:**
1. Locate each affected sequence diagram
2. Understand the bug's impact on module interactions
3. Update diagrams to show:
   - Corrected flow after fix
   - Proper error handling
   - Correct data flow
4. Ensure diagrams use Mermaid format
5. Update any related component or system diagrams
6. Add diagram references to bug README

**OUTPUT LOCATIONS:**
- docs/diagrams/ [or appropriate location]
- Bug README updated with diagram links

**REQUIRED OUTPUT:**
```
DIAGRAMS_UPDATED: [semicolon-separated list]
DIAGRAM_LOCATIONS: [semicolon-separated paths]
CHANGES_SUMMARY: [brief description of changes]
```
```

---

## Step 13: Update API Documentation

**CONDITION:** API_DOCUMENTATION_NEEDED = yes

**AGENT TASK: api-documenter**

**WORKER OUTPUT FROM STEP 11:**
- Affected API endpoints: [list]
- Bug fix details

**REQUEST:**
```
Update OpenAPI documentation to reflect the bug fix.

**BUG CONTEXT:**
- Bug ID: $BUG_ID
- Affected API Endpoints: $AFFECTED_API_ENDPOINTS
- Fix Details: [how API changed]

**API DOCUMENTATION TASK:**
1. Locate affected endpoints in OpenAPI specification
2. Update endpoint documentation for behavioral changes
3. Update request/response schemas if modified
4. Add or update error responses for bug-related errors
5. Document any new parameters or headers
6. Ensure examples reflect correct behavior
7. Add bug fix notes if appropriate

**OUTPUT LOCATIONS:**
- OpenAPI spec file [openapi.yaml/openapi.json]
- Interactive API docs
- Bug README updated with API doc links

**REQUIRED OUTPUT:**
```
API_SPEC_UPDATED: [yes|no]
ENDPOINTS_UPDATED: [semicolon-separated list]
SCHEMA_CHANGES: [semicolon-separated list]
DOC_LOCATIONS: [semicolon-separated paths]
```
```

---

## Step 14: Update Project Bug Documentation

### A. Update Main Bugs Index:

```bash
BUGS_INDEX="docs/bugs/README.md"

if [ -f "$BUGS_INDEX" ]; then
    cat >> "$BUGS_INDEX" << INDEXEOF

## $BUG_ID
**Status:** [Fixed|In Progress]
**Severity:** $SEVERITY
**Affected:** $AFFECTED_COMPONENTS
**Reported:** $(date +%Y-%m-%d)
**Branch:** $BRANCH_NAME
**Fixed:** $(date +%Y-%m-%d)

[One-line summary of the bug]

INDEXEOF

    echo "Updated bugs index: $BUGS_INDEX"
fi
```

### B. Mark Final TODO Phase:

```bash
# Mark Phase 5 as completed
sed -i "s/\[ \]\?\[ \] Phase 5: Documentation Updates \[PENDING\]/[x] Phase 5: Documentation Updates [COMPLETED]/" "$BUG_TODO"
```

---

## Step 15: Commit Changes

```bash
# Stage all changes
git add .

# Create commit
git commit -m "fix: resolve $BUG_ID

- Bug: $ERROR_SUMMARY
- Root cause: $ROOT_CAUSE
- Affected: $AFFECTED_COMPONENTS
- Fix: [brief fix description]
- Tests: [test info]
- Docs: [diagrams/API updated if applicable]

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"

# Update bug TODO with commit info
cat >> "$BUG_TODO" << COMMITEOF

## Git Commit
**Commit:** $(git log -1 --oneline)
**Committed on:** $(date +%Y-%m-%d %H:%M:%S)
**Author:** $(git log -1 --format='%an')

COMMITEOF

echo "Bug fix committed to git"
```

---

## Step 16: Output Summary

```bash
cat << SUMMARYEOF
✅ Bug fix workflow complete!

🐛 Bug ID: $BUG_ID
🔧 Severity: $SEVERITY
🌿 Branch: $BRANCH_NAME

📋 Bug Details:
   - Type: $BUG_TYPE
   - Affected: $AFFECTED_COMPONENTS
   - Root Cause: $ROOT_CAUSE
   - Location: $AFFECTED_FILE:$LINE_NUMBER

🔨 Fix Applied:
   - By: [senior-frontend|senior-backend]
   - Files Modified: [from fix details]
   - Validation Test: [test name]

✅ Tests: All passing
📈 Coverage: [from test results]%

📁 Documentation:
   - Bug Folder: $BUG_FOLDER
   - Bugs Index: docs/bugs/README.md

📈 Diagrams/API Docs:
   - Sequence Diagrams: [updated/N/A]
   - OpenAPI Docs: [updated/N/A]

🎯 Next Steps:
   1. Review the fix: git diff main
   2. Merge branch: git merge $BRANCH_NAME
   3. Deploy to staging/production

SUMMARYEOF
```

---

## Error Handling

### If error-resolver fails:
- Document raw input as best as possible
- Proceed with manual analysis
- Mark bug as "needs review" in status

### If similar bug search fails:
- Log error but continue with new bug creation
- Assume no similar bugs exist

### If branch creation fails:
- Check git repository status
- Resolve merge conflicts
- Allow manual branch creation

### If fix implementation fails:
- Document partial progress in bug TODO
- Mark bug as "needs developer intervention"
- Create issue for manual review

### If tests fail repeatedly:
- After 3 attempts, mark bug as "test failures blocked"
- Require user intervention to proceed

### If documentation updates fail:
- Log errors but continue
- Note in bug TODO that docs need manual update

---

## Success Criteria

Workflow is complete when:
- [x] Error analyzed by error-resolver
- [x] Bug documentation created/updated
- [x] Bugfix branch created (or feature branch used)
- [x] Application type determined by general-purpose
- [x] Fix implemented by appropriate developer
- [x] Tests generated by test-generator
- [x] Tests validated by test-automator
- [x] All tests passing (or failures documented)
- [x] Bug documentation updated
- [x] Documentation needs assessed by general-purpose
- [x] Sequence diagrams updated (if needed)
- [x] API documentation updated (if needed)
- [x] Project bug documentation updated
- [x] Changes committed to git

---

## Usage Examples

### Example 1: Fix from Error Folder
```bash
/bug-fix "logs/error-2025-01-15"

Input Type: folder
Workflow:
- Step 1: Parse folder path
- Step 2: error-resolver analyzes logs in folder
- Step 3: Creates new bug documentation
- Step 5: Creates bugfix branch
- Step 6: general-purpose determines app type
- Step 7: senior-frontend/backend implements fix
- Step 8: test-generator creates validation test
- Step 9: test-automator runs tests
- Steps 10-16: Update docs and commit

Result: Bug fixed, tested, documented, committed
```

### Example 2: Fix from Stacktrace
```bash
/bug-fix "TypeError: Cannot read property 'user' of undefined
    at UserService.getUser (/app/services/user.service.ts:45:19)
    at Component.render (/app/components/UserProfile.tsx:78:12)"

Input Type: stacktrace
Workflow:
- Step 1: Parse stacktrace
- Step 2: error-resolver extracts file/line/function
- Step 3: Creates bug: typeerror-user-service-userprofile
- Step 5: Creates bugfix branch
- Step 6: general-purpose detects frontend (React)
- Step 7: senior-frontend implements fix
- Step 8: test-generator creates test for getUser
- Step 9: test-automator validates fix
- Steps 10-16: Complete and commit

Result: Frontend bug fixed with full traceability
```

### Example 3: Fix from Error Message
```bash
/bug-fix "API returns 500 error when creating user with duplicate email"

Input Type: message
Workflow:
- Step 1: Parse error message
- Step 2: error-resolver analyzes and finds likely cause
- Step 3: Creates bug documentation
- Step 5: Creates bugfix branch
- Step 6: general-purpose determines app type (likely backend)
- Step 7: senior-backend implements fix
- Step 8: test-generator creates API test
- Step 9: test-automator validates fix
- Steps 10-16: Update docs including OpenAPI

Result: Backend bug fixed, API documented, committed
```

---

## Integration with Other Commands

This command is designed to work with:

- **feature-implement**: For fixing bugs discovered during feature implementation
- **worktree-init**: For isolated bug fix environments
- **worktree-deliver**: For creating PR after bug fix

**Recommended Workflow:**
```bash
# 1. (Optional) Create isolated worktree
/worktree-init "Fix critical authentication bug"

# 2. Fix the bug
/bug-fix "TypeError: Cannot read property..."

# 3. Deliver the fix
/worktree-deliver
```
