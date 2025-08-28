# TDD Core Principles

## The TDD Philosophy
TDD is about **designing through tests** - using tests as a specification tool to drive clean, focused code. It forces you to think about what your code should do before writing it, resulting in better design, higher confidence, and fewer bugs. The discipline of writing failing tests first ensures you only write code that's actually needed and verifiable.

## The Red-Green-Refactor Cycle
1. **Red** - Write a failing test first
2. **Green** - Write minimal code to make it pass  
3. **Refactor** - Clean up while keeping tests green

## Essential Rules
- **One test at a time** - Focus on single failing test
- **Test first** - No production code without a failing test
- **Minimal implementation** - Simplest code that passes
- **Test behavior, not implementation** - Focus on what, not how

## Test Quality
- **Fast** - Tests run in milliseconds/seconds
- **Independent** - Tests don't depend on each other
- **Descriptive names** - Clearly state what's being tested
- **Arrange-Act-Assert** - Set up, execute, verify pattern

## Key Practices
- Start with simplest test case
- One assertion per test when practical
- Mock external dependencies (APIs, databases, files)
- Keep tests simpler than production code
- Never commit failing tests
- Refactor regularly to avoid technical debt

## For Your Project
Focus TDD on:
- Document parsing edge cases
- LLM response validation
- Data transformation accuracy
- Export format correctness
- Error handling paths

**Remember**: Write the test that would catch the bug before fixing it.

## 🔄 Continuous Integration Practices
- **Commit early, commit often**: Check in working code/tests after each TDD cycle
- **Never leave broken tests**: Always commit with green tests
- **Commit message format**: Clear description + what was accomplished
- Each commit should represent a complete, testable feature increment

## 🎯 Primary Directives
1. **Simple**: Keep implementation minimal and focused
2. **Decoupled**: Use dependency injection and interfaces
3. **Testable**: Mock external dependencies, test business logic independently

