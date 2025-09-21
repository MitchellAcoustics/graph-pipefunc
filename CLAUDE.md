# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

This project uses `duty` for task automation. Use `uv run` for all Python commands:

### Core Development Tasks

- **Run tests**: `uv run duty test`
- **Run specific test**: `uv run duty test -m "test_name"`
- **Format code**: `uv run duty format`
- **Check code quality**: `uv run duty check-quality` (uses ruff)
- **Type checking**: `uv run duty check-types` (uses mypy)
- **Run all checks**: `uv run duty check` (quality + types + docs + API)

### Documentation

- **Serve docs locally**: `uv run duty docs` (localhost:8000)
- **Check docs build**: `uv run duty check-docs`

### Building and Publishing

- **Build package**: `uv run duty build`
- **Coverage report**: `uv run duty coverage`

## Architecture Overview

### Core Design Philosophy

graph-pipefunc extends [pipefunc](https://github.com/pipefunc/pipefunc) to provide NetworkX graph integration. The library follows pipefunc's elegant automatic dependency detection through parameter name matching, avoiding manual dependency specifications.

**Key Principle**: Parameter names = Dependencies (mirrors pipefunc exactly)

### Current Implementation

- **Composition over Inheritance**: `GraphPipeline` wraps `Pipeline` using transparent delegation via `__getattribute__`
- **Automatic Graph Data Injection**: `prepare_graph_data()` makes graph components available as named parameters
- **Standard PipeFunc Integration**: Operations create standard `PipeFunc` objects, leveraging pipefunc's DAG execution

### Module Structure

#### Core Components

- `_core.py`: `GraphPipeline` class with transparent delegation to pipefunc's `Pipeline`
- `_operations.py`: Decorators `@graph_operation`, `@node_operation`, `@edge_operation`
- `__init__.py`: Public API exports

#### Internal Components

- `_internal/cli.py`: Command-line interface
- `_internal/debug.py`: Debugging utilities
- `_mapspec.py`: Extended MapSpec functionality
- `_utils.py`: Utility functions

### Enhanced Architecture Plan

**Vision**: Enable automatic state propagation across graph/node/edge operation levels with dependency chains like node�node�graph�edge�node�graph.

**Approach**: Extend pipefunc's parameter space with computed results and rich graph context, letting pipefunc's existing DAG execution handle all dependencies automatically.

**Key Enhancement Areas**:

1. **Rich Context Injection**: Auto-provide parameters like `neighbors`, `degree`, `subgraph` based on function signatures
2. **Cross-Level Dependencies**: Make node operation results available to graph operations and vice versa through parameter names
3. **Automatic Aggregation**: Convert node-level results to graph-level parameters seamlessly

### Example Usage Pattern

```python
@graph_operation(output_name="density")
def compute_density(graph):
    return nx.density(graph)

@node_operation(output_name="centrality")
def compute_centrality(node_id, attrs, neighbors, density):  # Auto-dependencies!
    return len(neighbors) * density * attrs.get("weight", 1.0)

# Pipeline automatically detects: density � centrality via parameter name matching
```

### Test Architecture

- **API Tests**: Ensure public API completeness and documentation coverage (`test_api.py`)
- **CLI Tests**: Command-line interface functionality (`test_cli.py`)
- **Griffe Integration**: Automatic API documentation validation

### Configuration Files

- **Ruff**: `config/ruff.toml` (code quality and formatting)
- **MyPy**: `config/mypy.ini` (type checking)
- **Pytest**: `config/pytest.ini` (testing configuration)
- **Coverage**: `config/coverage.ini` (coverage reporting)

## Development Context

This is an early-stage library (no releases yet) that aims to make NetworkX graph analysis as seamless as standard data processing with pipefunc. The focus is on automatic dependency detection and state propagation, eliminating manual pipeline management for graph-based workflows.
