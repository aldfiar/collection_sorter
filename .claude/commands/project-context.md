---
allowed-tools: Skill, TaskCreate, TaskUpdate, TaskGet, TaskList, Read, Write, Edit, Bash(mkdir:*), Bash(ls:*), Bash(find:*), Bash(cat:*), Bash(grep:*), Bash(git:*), Glob, Grep
argument-hint: "[<feature-name>] | [--init] | [--update] | [--analyze]"
description: "Manage project documentation and context for any language. Detects project language (Node.js, Python, Go, Java, .NET, Ruby, Rust, PHP), activates corresponding environment, ensures key documentation exists (project_structure.md, architecture/ with Mermaid diagrams and OpenAPI specs), stores feature tasks under docs/, and maintains project environment context for all tasks."
---

# Project Context Manager

Understand and manage project documentation with comprehensive context analysis: $ARGUMENTS

## Overview

This command ensures project documentation is complete, up-to-date, and properly structured for **any programming language**. It detects the project language, activates the corresponding environment, reads project README, analyzes the docs folder structure, creates missing documentation, and maintains project context for all development tasks.

## Step 1: Parse Arguments and Determine Mode

Parse `$ARGUMENTS` to determine the operation mode:

### Operation Modes:

1. **`--init`** (or no arguments): Initial project documentation setup
2. **`--update`**: Update existing documentation
3. **`--analyze`**: Analyze documentation gaps
4. **`<feature-name>`**: Create documentation for a specific feature

---

## Step 2: Detect Project Language and Activate Environment

### 2.1 Detect Programming Language

Detect the primary programming language by analyzing project files:

```bash
# Language detection based on project files
PROJECT_LANGUAGE="unknown"
PACKAGE_MANAGER="none"
BUILD_TOOL="none"

# Check for package/dependency files
if [ -f "package.json" ]; then
    PROJECT_LANGUAGE="javascript"  # or typescript
    PACKAGE_MANAGER="npm"
    if [ -f "package-lock.json" ]; then
        PACKAGE_MANAGER="npm"
    elif [ -f "yarn.lock" ]; then
        PACKAGE_MANAGER="yarn"
    elif [ -f "pnpm-lock.yaml" ]; then
        PACKAGE_MANAGER="pnpm"
    elif [ -f "bun.lockb" ]; then
        PACKAGE_MANAGER="bun"
    fi

elif [ -f "requirements.txt" ] || [ -f "pyproject.toml" ] || [ -f "setup.py" ] || [ -f "Pipfile" ]; then
    PROJECT_LANGUAGE="python"
    if [ -f "Pipfile.lock" ]; then
        PACKAGE_MANAGER="pipenv"
    elif [ -f "poetry.lock" ]; then
        PACKAGE_MANAGER="poetry"
    else
        PACKAGE_MANAGER="pip"
    fi

elif [ -f "go.mod" ]; then
    PROJECT_LANGUAGE="go"
    PACKAGE_MANAGER="go"

elif [ -f "pom.xml" ] || [ -f "build.gradle" ] || [ -f "build.gradle.kts" ]; then
    PROJECT_LANGUAGE="java"
    if [ -f "pom.xml" ]; then
        BUILD_TOOL="maven"
    else
        BUILD_TOOL="gradle"
    fi

elif [ -f "*.csproj" ] || [ -f "*.sln" ]; then
    PROJECT_LANGUAGE="csharp"
    PACKAGE_MANAGER="nuget"

elif [ -f "Gemfile" ]; then
    PROJECT_LANGUAGE="ruby"
    PACKAGE_MANAGER="bundler"

elif [ -f "Cargo.toml" ]; then
    PROJECT_LANGUAGE="rust"
    PACKAGE_MANAGER="cargo"

elif [ -f "composer.json" ]; then
    PROJECT_LANGUAGE="php"
    PACKAGE_MANAGER="composer"

elif [ -f "*.vbproj" ] || [ -f "*.vcxproj" ]; then
    PROJECT_LANGUAGE="vb"  # Visual Basic

else
    # Check by file extensions in src/
    if find src -name "*.ts" -o -name "*.tsx" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="typescript"
    elif find src -name "*.js" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="javascript"
    elif find src -name "*.go" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="go"
    elif find src -name "*.py" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="python"
    elif find src -name "*.java" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="java"
    elif find src -name "*.rs" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="rust"
    elif find src -name "*.rb" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="ruby"
    elif find src -name "*.php" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="php"
    elif find src -name "*.cs" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="csharp"
    elif find src -name "*.fs" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="fsharp"
    elif find src -name "*.cpp" -o -name "*.cc" -o -name "*.cxx" -o -name "*.h" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="cpp"
    elif find src -name "*.c" 2>/dev/null | grep -q .; then
        PROJECT_LANGUAGE="c"
    fi
fi

echo "Detected Language: $PROJECT_LANGUAGE"
echo "Package Manager: $PACKAGE_MANAGER"
[ -n "$BUILD_TOOL" ] && echo "Build Tool: $BUILD_TOOL"
```

### 2.2 Activate Language-Specific Environment

```bash
# Activate environment based on detected language
case "$PROJECT_LANGUAGE" in
    python)
        # Python virtual environment
        if [ -f ".venv/bin/activate" ]; then
            source .venv/bin/activate
            echo "Python virtual environment activated: $(python --version)"
        elif [ -f "venv/bin/activate" ]; then
            source venv/bin/activate
            echo "Python virtual environment activated: $(python --version)"
        elif [ -f ".python-version" ]; then
            echo "Python version file found: $(cat .python-version)"
        else
            echo "No Python virtual environment found"
            echo "Create with: python -m venv .venv"
        fi
        ;;

    javascript|typescript)
        # Node.js environment
        if [ -d "node_modules" ]; then
            echo "Node.js dependencies installed"
            if command -v node &> /dev/null; then
                echo "Node version: $(node --version)"
            fi
        else
            echo "No node_modules found"
            echo "Install dependencies with: $PACKAGE_MANAGER install"
        fi
        ;;

    go)
        # Go environment
        if [ -n "$GOPATH" ]; then
            echo "GOPATH: $GOPATH"
        fi
        if command -v go &> /dev/null; then
            echo "Go version: $(go version)"
        fi
        ;;

    java)
        # Java environment
        if [ -d "target" ] || [ -d "build" ]; then
            echo "Java build output found"
        fi
        if command -v java &> /dev/null; then
            echo "Java version: $(java -version 2>&1 | head -1)"
        fi
        if [ "$BUILD_TOOL" = "maven" ] && command -v mvn &> /dev/null; then
            echo "Maven version: $(mvn --version | head -1)"
        elif [ "$BUILD_TOOL" = "gradle" ] && [ -f "./gradlew" ]; then
            echo "Gradle wrapper available"
        fi
        ;;

    csharp)
        # .NET environment
        if command -v dotnet &> /dev/null; then
            echo " dotnet version: $(dotnet --version)"
        fi
        ;;

    rust)
        # Rust environment
        if command -v cargo &> /dev/null; then
            echo "Cargo version: $(cargo --version)"
        fi
        ;;

    ruby)
        # Ruby environment
        if [ -d "vendor/bundle" ]; then
            echo "Bundler dependencies installed"
            # Use bundle exec for commands
        elif command -v ruby &> /dev/null; then
            echo "Ruby version: $(ruby --version)"
        fi
        ;;

    php)
        # PHP environment
        if [ -d "vendor" ]; then
            echo "Composer dependencies installed"
        fi
        if command -v php &> /dev/null; then
            echo "PHP version: $(php --version | head -1)"
        fi
        ;;

    cpp|c)
        # C/C++ environment
        if [ -f "Makefile" ] || [ -f "CMakeLists.txt" ]; then
            echo "Build system detected"
        fi
        ;;

    *)
        echo "Language-specific environment activation not implemented for: $PROJECT_LANGUAGE"
        ;;
esac
```

---

## Step 3: Read Project README.md

```bash
# Find README file (case-insensitive)
README_FILE=$(find . -maxdepth 1 -iname "README*" | head -1)

if [ -n "$README_FILE" ]; then
    echo "Found project README: $README_FILE"
else
    echo "No README.md found in project root"
fi
```

### README Analysis Checklist:
- Project name and description
- Technology stack
- Installation instructions
- Usage examples
- Project structure overview
- Key features
- Dependencies
- Configuration

---

## Step 4: Analyze Existing Documentation Structure

```bash
# Check if docs folder exists
if [ ! -d "docs" ]; then
    echo "Creating docs folder..."
    mkdir -p docs
fi

# Create architecture subfolder
if [ ! -d "docs/architecture" ]; then
    mkdir -p docs/architecture
fi

# List existing documentation
find docs -type f -name "*.md" 2>/dev/null || echo "No markdown files in docs/"
```

### Documentation Inventory:

**Check for these files:**
- [ ] `docs/project_structure.md` - Project structure with modules, interfaces, tech stack
- [ ] `docs/architecture/` - Architecture diagrams folder
- [ ] `docs/architecture/sequence-diagrams.md` - Sequence diagrams in Mermaid
- [ ] `docs/architecture/openapi.yaml` - OpenAPI specification (if REST API)
- [ ] `docs/architecture/system-interactions.md` - System interaction diagrams

---

## Step 5: Detect Project Type and Framework

```bash
# Detect frameworks and patterns
FRAMEWORK="none"
PROJECT_TYPE="unknown"

case "$PROJECT_LANGUAGE" in
    javascript|typescript)
        # Detect JS/TS frameworks
        if grep -q "\"react\"" package.json 2>/dev/null; then
            FRAMEWORK="react"
            PROJECT_TYPE="frontend"
        elif grep -q "\"vue\"" package.json 2>/dev/null; then
            FRAMEWORK="vue"
            PROJECT_TYPE="frontend"
        elif grep -q "\"@angular\"" package.json 2>/dev/null; then
            FRAMEWORK="angular"
            PROJECT_TYPE="frontend"
        elif grep -q "\"svelte\"" package.json 2>/dev/null; then
            FRAMEWORK="svelte"
            PROJECT_TYPE="frontend"
        elif grep -q "\"next\"" package.json 2>/dev/null; then
            FRAMEWORK="nextjs"
            PROJECT_TYPE="fullstack"
        elif grep -q "\"nuxt\"" package.json 2>/dev/null; then
            FRAMEWORK="nuxtjs"
            PROJECT_TYPE="fullstack"
        elif grep -q "\"express\"" package.json 2>/dev/null; then
            FRAMEWORK="express"
            PROJECT_TYPE="backend"
        elif grep -q "\"fastify\"" package.json 2>/dev/null; then
            FRAMEWORK="fastify"
            PROJECT_TYPE="backend"
        elif grep -q "\"nest\"" package.json 2>/dev/null; then
            FRAMEWORK="nestjs"
            PROJECT_TYPE="backend"
        fi
        ;;

    python)
        # Detect Python frameworks
        if [ -d "django*" ] || grep -q "django" requirements.txt 2>/dev/null; then
            FRAMEWORK="django"
            PROJECT_TYPE="fullstack"
        elif [ -f "manage.py" ]; then
            FRAMEWORK="django"
            PROJECT_TYPE="fullstack"
        elif grep -q "flask" requirements.txt 2>/dev/null; then
            FRAMEWORK="flask"
            PROJECT_TYPE="backend"
        elif grep -q "fastapi" requirements.txt 2>/dev/null || grep -q "fastapi" pyproject.toml 2>/dev/null; then
            FRAMEWORK="fastapi"
            PROJECT_TYPE="backend"
        elif grep -q "tornado" requirements.txt 2>/dev/null; then
            FRAMEWORK="tornado"
            PROJECT_TYPE="backend"
        fi
        ;;

    java)
        # Detect Java frameworks
        if grep -q "spring" pom.xml 2>/dev/null || grep -q "spring" build.gradle 2>/dev/null; then
            FRAMEWORK="spring"
            PROJECT_TYPE="backend"
        elif grep -q "quarkus" pom.xml 2>/dev/null || grep -q "quarkus" build.gradle 2>/dev/null; then
            FRAMEWORK="quarkus"
            PROJECT_TYPE="backend"
        elif grep -q "micronaut" pom.xml 2>/dev/null || grep -q "micronaut" build.gradle 2>/dev/null; then
            FRAMEWORK="micronaut"
            PROJECT_TYPE="backend"
        fi
        ;;

    go)
        # Detect Go frameworks
        if grep -q "gin" go.mod 2>/dev/null; then
            FRAMEWORK="gin"
            PROJECT_TYPE="backend"
        elif grep -q "echo" go.mod 2>/dev/null; then
            FRAMEWORK="echo"
            PROJECT_TYPE="backend"
        elif grep -q "fiber" go.mod 2>/dev/null; then
            FRAMEWORK="fiber"
            PROJECT_TYPE="backend"
        fi
        ;;

    csharp)
        # Detect .NET frameworks
        if grep -q "Microsoft.AspNetCore" *.csproj 2>/dev/null; then
            FRAMEWORK="aspnet"
            PROJECT_TYPE="fullstack"
        fi
        ;;
esac

echo "Framework: $FRAMEWORK"
echo "Project Type: $PROJECT_TYPE"
```

---

## Step 6: Create Language-Specific project_structure.md

### 6.1 Create `docs/project_structure.md` Template

```markdown
# Project Structure

## Overview
[Project description from README or analysis]

## Technology Stack

### Language
**Detected:** $PROJECT_LANGUAGE

### Frameworks
**Detected:** $FRAMEWORK

### Package Manager
**Detected:** $PACKAGE_MANAGER
[Additional build tools if applicable]

### Database
[Database technology if applicable]

### Infrastructure
[Deployment, containerization, CI/CD]

### Development Tools
[Testing, linting, build tools for $PROJECT_LANGUAGE]

## Architecture
[High-level architecture overview]

## Module Structure
[directory tree for the detected language]

## Modules and Their Purposes

[List modules with their purposes, key components, public interfaces, dependencies]

## Common Libraries
[Shared utilities, helpers, and common code]

## Public Interfaces
[External APIs, CLI commands, public modules]

## Development Guidelines
- Coding standards for $PROJECT_LANGUAGE
- Testing requirements
- Documentation standards
- Git workflow

## Features
| Feature | Status | Location |
|---------|--------|----------|
| [Feature 1] | [Status] | docs/features/[feature-1]/ |
```

---

## Step 7: Create Missing Architecture Documentation

### 7.1 Create `docs/architecture/` Folder Structure

```bash
# Create architecture subfolders
mkdir -p docs/architecture/sequences
mkdir -p docs/architecture/flows
mkdir -p docs/architecture/components
```

### 7.2 Create Architecture Diagrams

**Use diagram-architect agent:**

```
Use the diagram-architect skill to create architecture diagrams for this $PROJECT_LANGUAGE project.

Context:
- Language: $PROJECT_LANGUAGE
- Framework: $FRAMEWORK
- Project Type: $PROJECT_TYPE

Generate the following diagrams in Mermaid format:
1. System context diagram showing external systems and integrations
2. Component diagram showing main modules and their relationships
3. Sequence diagrams for key user flows
4. Data flow diagram showing how data moves through the system

Save all diagrams in docs/architecture/ with appropriate filenames.
```

### 7.3 Create OpenAPI Specification (if REST API)

**For REST APIs, use api-documenter agent:**

```
Use the api-documenter skill to generate OpenAPI specification for this $PROJECT_LANGUAGE API.

Context:
- Language: $PROJECT_LANGUAGE
- Framework: $FRAMEWORK
- API Type: REST

Generate:
1. Complete OpenAPI 3.1 specification
2. Request/response schemas
3. Authentication documentation
4. Error response documentation

Save as: docs/architecture/openapi.yaml
```

---

## Step 8: Use Language-Specific Skills

### Skill Invocation by Language

```bash
# Based on detected language, invoke appropriate skills

case "$PROJECT_LANGUAGE" in
    javascript|typescript)
        # Use frontend-developer or backend-developer skills
        echo "Using JavaScript/TypeScript specialist skills"
        ;;

    python)
        # Use python-patterns skill
        echo "Using Python specialist skills"
        ;;

    java)
        # Use backend-dev-guidelines for Java patterns
        echo "Using Java specialist skills"
        ;;

    go)
        # Use backend-dev-guidelines for Go patterns
        echo "Using Go specialist skills"
        ;;

    csharp)
        # Use backend-dev-guidelines for .NET patterns
        echo "Using .NET specialist skills"
        ;;
esac
```

---

## Step 9: Feature Documentation Mode

When a feature name is provided, create feature-specific documentation:

```bash
# Sanitize feature name
FEATURE_NAME=$(echo "$1" | tr '[:upper:]' '[:lower:]' | tr ' ' '-')

# Create feature directory
mkdir -p "docs/$FEATURE_NAME"
```

### Create Feature Documentation Files:

1. **`docs/<feature-name>/README.md`** - Feature overview
2. **`docs/<feature-name>/tasks.md`** - Implementation tasks
3. **`docs/<feature-name>/architecture.md`** - Technical details

---

## Step 10: Output Summary

```
✅ Project context initialized!

🔍 Project Analysis:
   - Language: $PROJECT_LANGUAGE
   - Framework: $FRAMEWORK
   - Project Type: $PROJECT_TYPE
   - Package Manager: $PACKAGE_MANAGER
   - Environment: [Activated/Not found]

📁 Documentation Structure:
   - docs/project_structure.md
   - docs/architecture/
   - docs/architecture/sequences/
   - docs/architecture/flows/
   - docs/architecture/components/

📊 Documentation Status:
   - README.md: [Found/Missing]
   - project_structure.md: [Created/Updated]
   - Architecture diagrams: [Created/Pending]
   - OpenAPI spec: [Created/Not applicable]

🎯 Next Steps:
   1. Review and update docs/project_structure.md
   2. Generate detailed architecture diagrams
   3. Create API documentation if applicable
   4. Add feature documentation as needed
```

---

## Language-Specific Environment Detection

| Language | Package Files | Environment Activation | Package Manager |
|----------|---------------|----------------------|----------------|
| **Python** | requirements.txt, pyproject.toml, setup.py, Pipfile | `source .venv/bin/activate` | pip, pipenv, poetry |
| **JavaScript/TypeScript** | package.json | `node node_modules` | npm, yarn, pnpm, bun |
| **Go** | go.mod | `GOPATH` check | go |
| **Java** | pom.xml, build.gradle | `JAVA_HOME` check | Maven, Gradle |
| **C#** | *.csproj, *.sln | `dotnet` CLI | NuGet |
| **Ruby** | Gemfile | `bundle exec` prefix | bundler |
| **Rust** | Cargo.toml | `cargo` command | cargo |
| **PHP** | composer.json | `vendor/` check | composer |
| **C/C++** | Makefile, CMakeLists.txt | build system check | Make, CMake |

---

## Error Handling

### If language detection fails:
- Analyze source file extensions
- Ask user for language specification
- Default to generic documentation template

### If environment activation fails:
- Continue without environment
- Note limitation in output
- Suggest setup instructions

### If README.md not found:
- Create basic README template
- Analyze package files for project info
- Infer structure from source code

---

## Success Criteria

Command is complete when:
- [x] Project language detected
- [x] Environment activated (if available)
- [x] README.md analyzed
- [x] docs/ folder structure created
- [x] project_structure.md created/updated with language info
- [x] docs/architecture/ folder created
- [x] Architecture diagrams generated
- [x] OpenAPI spec created (if API exists)
- [x] Summary report displayed

---

## Usage Examples

### Example 1: Node.js Project
```
/project-context

Detects: Language=javascript, Framework=react, PackageManager=npm
Activates: node_modules check
Creates: docs/project_structure.md with JS/TS structure
```

### Example 2: Python Project
```
/project-context

Detects: Language=python, Framework=django, PackageManager=pip
Activates: source .venv/bin/activate
Creates: docs/project_structure.md with Python structure
```

### Example 3: Go Project
```
/project-context

Detects: Language=go, Framework=gin, PackageManager=go
Activates: GOPATH check
Creates: docs/project_structure.md with Go structure
```

### Example 4: Java Project
```
/project-context

Detects: Language=java, Framework=spring, BuildTool=maven
Activates: JAVA_HOME check
Creates: docs/project_structure.md with Java structure
```

---

## Integration with Other Commands

This command provides context for:
- **feature-architect**: Uses project_structure.md for architecture decisions
- **feature-implement**: Uses language detection for correct developer agent
- **test-generator**: References docs for test context and language patterns
- **bug-fix**: Uses language and environment info for debugging

Maintain project context to ensure all commands have accurate project information for any programming language.
