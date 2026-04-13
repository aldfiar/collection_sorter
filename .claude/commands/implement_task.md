Feature description and status under folder: $ARGUMENTS.

Create separate git branch for feature.

Use the Task tool to delegate to specialized agents in sequence:
1.  **Backend Implementation**
    - Use Task tool with subagent_type="python-pro"
    - Prompt: "Write implementation for feature described in folder: $ARGUMENTS. Write minimal code to implement task

2. **Code review**
    - Use Task tool with subagent_type="code-reviewer"
    - Prompt: "Review code from [from step 1"

3. **Test Creating**
    - Use Task tool with subagent_type="test-generator"
    - Prompt: "Write comprehensive tests for: $ARGUMENTS. Cover functionality created: [from step 1]"

4. **Test Execute**
    - Use Task tool with subagent_type="test-runner"
    - Prompt: "Run only tests to verify code [from step 1] is works as intended" 
    - 
5. **Debug**
    - Use Task tool with subagent_type="debugger"
    - Promt: "Fix issues if test [from step 4] are failed"
   
5. **Documentation**
 - Use Task tool with subagent_type="document-specialist"
 - Prompt: "Update current document for: $ARGUMENTS."

6. **Commit changes**
- Use Task tool with subagent_type="git-flow-manager"
- Prompt: "Commit changes in branch for: $ARGUMENTS."


