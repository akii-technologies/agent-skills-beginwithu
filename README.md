# Agent Skills Collection

A curated, audited, multi-domain collection of **104 AI Agent Skills** (`SKILL.md`) spanning Senior Software Engineering, Programming Languages, Linux & DevOps, Video Generation, Image & Visual Design, and Security — aggregated from **13 verified open-source repositories** (100% MIT / Apache-2.0) plus local custom skills.

Compatible with **Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**, **Gemini CLI**, and any harness supporting the open [Agent Skills](https://agentskills.io) `SKILL.md` standard.

## Quick Install

Clone this repository and install all skills or only the categories you need:

```bash
git clone https://github.com/beginwithu/agent-skills.git
cd agent-skills

# Install all skills into Antigravity (~/.gemini/config/skills)
./scripts/install.sh --target antigravity --all

# Install specific categories into Claude Code (~/.claude/skills)
./scripts/install.sh --target claude --category senior-swe --category linux-devops

# Install into Codex (~/.codex/skills) or a custom project directory
./scripts/install.sh --target codex --category programming
./scripts/install.sh --dir /path/to/project/.agents/skills --copy --category video --category image-design
```

Available categories: `senior-swe` (28), `programming` (17), `linux-devops` (27), `video` (11), `image-design` (13), `security-meta` (8).

## Catalog Overview

| Category | ID | Skills |
| :--- | :--- | :---: |
| [Senior Software Engineering & Architecture](#senior-software-engineering--architecture) | `senior-swe` | 28 |
| [Programming Languages, Frameworks & Databases](#programming-languages-frameworks--databases) | `programming` | 17 |
| [Linux World, Terminal, Containers & DevOps](#linux-world-terminal-containers--devops) | `linux-devops` | 27 |
| [Video Generation, Animation & Editing](#video-generation-animation--editing) | `video` | 11 |
| [Image Generation, Visual Design & UI/UX](#image-generation-visual-design--uiux) | `image-design` | 13 |
| [Security, Testing, Meta-Skills & Writing](#security-testing-meta-skills--writing) | `security-meta` | 8 |

## Senior Software Engineering & Architecture

| Skill | Description | Source | License |
| :--- | :--- | :--- | :--- |
| [`api-and-interface-design`](./skills/api-and-interface-design/SKILL.md) | Guides stable API and interface design. Use when designing APIs, module boundaries, or any public interface. Use when creating REST or Grap… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`brainstorming`](./skills/brainstorming/SKILL.md) | You MUST use this before any creative work - creating features, building components, adding functionality, modifying behavior, or planning… | [`obra/superpowers`](https://github.com/obra/superpowers) | `MIT` |
| [`ci-cd-and-automation`](./skills/ci-cd-and-automation/SKILL.md) | Automates CI/CD pipeline setup. Use when setting up or modifying build and deployment pipelines. Use when you need to automate quality gate… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`code-review-and-quality`](./skills/code-review-and-quality/SKILL.md) | Conducts multi-axis code review. Use before merging any change. Use when reviewing code written by yourself, another agent, or a human. Use… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`code-simplification`](./skills/code-simplification/SKILL.md) | Simplifies code for clarity. Use when refactoring code for clarity without changing behavior. Use when code works but is harder to read, ma… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`diagnosing-bugs`](./skills/diagnosing-bugs/SKILL.md) | Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throw… | [`mattpocock/skills`](https://github.com/mattpocock/skills) | `MIT` |
| [`documentation-and-adrs`](./skills/documentation-and-adrs/SKILL.md) | Records decisions and documentation, and detects when documentation has drifted from the code it describes. Use when you need to document a… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`domain-modeling`](./skills/domain-modeling/SKILL.md) | Build and sharpen a project's domain model. Use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or edi… | [`mattpocock/skills`](https://github.com/mattpocock/skills) | `MIT` |
| [`improve-codebase-architecture`](./skills/improve-codebase-architecture/SKILL.md) | Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick. | [`mattpocock/skills`](https://github.com/mattpocock/skills) | `MIT` |
| [`observability-and-instrumentation`](./skills/observability-and-instrumentation/SKILL.md) | Instruments code so production behavior is visible and diagnosable. Use when adding logging, metrics, tracing, or alerting. Use when shippi… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`performance-optimization`](./skills/performance-optimization/SKILL.md) | Optimizes application performance across frontend, backend, queries, and databases. Use when performance requirements exist, when you suspe… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`planning-and-task-breakdown`](./skills/planning-and-task-breakdown/SKILL.md) | Breaks work into ordered tasks. Use when you have a spec or clear requirements and need to break work into implementable tasks. Use when a… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`security-and-hardening`](./skills/security-and-hardening/SKILL.md) | Hardens code against vulnerabilities. Use when auditing an input handler for vulnerabilities, when handling user input, authentication, dat… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`senior-architect`](./skills/senior-architect/SKILL.md) | System architecture decisions with a written rationale: monolith vs microservices, database choice, scaling limits, ADRs, Mermaid diagrams.… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-backend`](./skills/senior-backend/SKILL.md) | Build and fix backend services: REST or GraphQL APIs, auth, microservices, PostgreSQL queries, migrations and load tests. Use whenever the… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-computer-vision`](./skills/senior-computer-vision/SKILL.md) | Computer vision models: object detection, segmentation, training a custom model, and optimizing or deploying inference (YOLO, DETR, SAM, ON… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-devops`](./skills/senior-devops/SKILL.md) | Set up CI/CD pipelines, infrastructure as code, containers and deployments on AWS, GCP or Azure. Use whenever the user needs a build or dep… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-frontend`](./skills/senior-frontend/SKILL.md) | Build and review React, Next.js, TypeScript or Tailwind frontends: components, scaffolding, performance and bundle size. Use whenever the u… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-fullstack`](./skills/senior-fullstack/SKILL.md) | Start a fullstack project or audit a codebase: pick a stack (Next.js, FastAPI, MERN, Django), scaffold it and score code quality. Use whene… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-ml-engineer`](./skills/senior-ml-engineer/SKILL.md) | Use for putting ML models or LLM features into production: deployment, MLOps, drift monitoring, RAG pipelines, LLM API cost and retries. De… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-qa`](./skills/senior-qa/SKILL.md) | Write and improve tests for React or Next.js apps: Jest, React Testing Library, MSW mocks, Playwright E2E, coverage gaps. Use whenever the… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`senior-security`](./skills/senior-security/SKILL.md) | Check if a design or code is secure: STRIDE threat model, DREAD risk scores, leaked secret scan. Use whenever the user asks what could be a… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`spec-driven-development`](./skills/spec-driven-development/SKILL.md) | Creates specs before coding. Use when starting a new project, feature, or significant change and no specification exists yet. Use when draf… | [`addyosmani/agent-skills`](https://github.com/addyosmani/agent-skills) | `MIT` |
| [`systematic-debugging`](./skills/systematic-debugging/SKILL.md) | Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes | [`obra/superpowers`](https://github.com/obra/superpowers) | `MIT` |
| [`test-driven-development`](./skills/test-driven-development/SKILL.md) | Use when implementing any feature or bugfix, before writing implementation code | [`obra/superpowers`](https://github.com/obra/superpowers) | `MIT` |
| [`using-git-worktrees`](./skills/using-git-worktrees/SKILL.md) | Use when starting feature work that needs isolation from current workspace or before executing implementation plans - ensures an isolated w… | [`obra/superpowers`](https://github.com/obra/superpowers) | `MIT` |
| [`verification-before-completion`](./skills/verification-before-completion/SKILL.md) | Use when about to claim work is complete, fixed, or passing, before committing or creating PRs - requires running verification commands and… | [`obra/superpowers`](https://github.com/obra/superpowers) | `MIT` |
| [`writing-plans`](./skills/writing-plans/SKILL.md) | Use when you have a spec or requirements for a multi-step task, before touching code | [`obra/superpowers`](https://github.com/obra/superpowers) | `MIT` |

## Programming Languages, Frameworks & Databases

| Skill | Description | Source | License |
| :--- | :--- | :--- | :--- |
| [`cpp-coding-standards`](./skills/cpp-coding-standards/SKILL.md) | C++ coding standards based on the C++ Core Guidelines (isocpp.github.io). Use when writing, reviewing, or refactoring C++ code to enforce m… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`cpp-testing`](./skills/cpp-testing/SKILL.md) | Use only when writing/updating/fixing C++ tests, configuring GoogleTest/CTest, diagnosing failing or flaky tests, or adding coverage/saniti… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`database-migrations`](./skills/database-migrations/SKILL.md) | Safe, reversible database migration patterns: forward-only production changes, expand-contract zero-downtime renames, concurrent indexes, b… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`fastapi-patterns`](./skills/fastapi-patterns/SKILL.md) | FastAPI best practices covering project structure, Pydantic v2 schemas, dependency injection, async handlers, authentication, authorization… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`golang-patterns`](./skills/golang-patterns/SKILL.md) | Idiomatic Go patterns, best practices, and conventions for building robust, efficient, and maintainable Go applications. Use when writing o… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`golang-testing`](./skills/golang-testing/SKILL.md) | Go testing patterns including table-driven tests, subtests, benchmarks, fuzzing, and test coverage. Follows TDD methodology with idiomatic… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`hexagonal-architecture`](./skills/hexagonal-architecture/SKILL.md) | Design, implement, and refactor Ports & Adapters systems with clear domain boundaries, dependency inversion, and testable use-case orchestr… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`latency-critical-systems`](./skills/latency-critical-systems/SKILL.md) | Optimize and verify latency-sensitive systems — realtime dashboards, market data feeds, streaming agents, execution gateways, queues, and c… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`postgres-patterns`](./skills/postgres-patterns/SKILL.md) | PostgreSQL database patterns for query optimization, schema design, indexing, and security. Based on Supabase best practices. Use when desi… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`python-patterns`](./skills/python-patterns/SKILL.md) | Pythonic idioms, PEP 8 standards, type hints, and best practices for building robust, efficient, and maintainable Python applications. Use… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`python-testing`](./skills/python-testing/SKILL.md) | Python testing strategies using pytest, TDD methodology, fixtures, mocking, parametrization, and coverage requirements. Use when writing py… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`react-patterns`](./skills/react-patterns/SKILL.md) | React 18/19 patterns including hooks discipline, server/client component boundaries, Suspense + error boundaries, form actions, data fetchi… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`react-performance`](./skills/react-performance/SKILL.md) | React and Next.js performance optimization patterns adapted from Vercel Engineering's React Best Practices (https://github.com/vercel-labs/… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`redis-patterns`](./skills/redis-patterns/SKILL.md) | Redis data structure patterns, caching strategies, distributed locks, rate limiting, pub/sub, and connection management for production appl… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`rust-patterns`](./skills/rust-patterns/SKILL.md) | Idiomatic Rust patterns, ownership, error handling, traits, concurrency, and best practices for building safe, performant applications. Use… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`rust-testing`](./skills/rust-testing/SKILL.md) | Rust testing patterns including unit tests, integration tests, async testing, property-based testing, mocking, and coverage. Follows TDD me… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`typescript-patterns`](./skills/typescript-patterns/SKILL.md) | TypeScript patterns for strict, type-safe, maintainable code in modern TypeScript and JavaScript applications. Covers strict compiler confi… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |

## Linux World, Terminal, Containers & DevOps

| Skill | Description | Source | License |
| :--- | :--- | :--- | :--- |
| [`devops-terraform-modules`](./skills/devops-terraform-modules/SKILL.md) | Covers designing Terraform modules that are reusable and composable rather than copy-pasted or over-engineered — clean input/output interfa… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`docker-build-strategies`](./skills/docker-build-strategies/SKILL.md) | Use this skill when writing, reviewing, or optimizing Dockerfiles, even if the user just says their image is too large, their build is slow… | [`docker/skills`](https://github.com/docker/skills) | `Apache-2.0` |
| [`docker-compose-patterns`](./skills/docker-compose-patterns/SKILL.md) | Use this skill when creating, modifying, or debugging Docker Compose configurations, even if the user just says they need to wire services… | [`docker/skills`](https://github.com/docker/skills) | `Apache-2.0` |
| [`docker-destructive-guardrails`](./skills/docker-destructive-guardrails/SKILL.md) | Use this skill before running, or recommending, any Docker command that deletes, wipes, resets, or otherwise irreversibly changes state — e… | [`docker/skills`](https://github.com/docker/skills) | `Apache-2.0` |
| [`docker-project-foundations`](./skills/docker-project-foundations/SKILL.md) | Use this skill when setting up, initializing, or Dockerizing a project, even if the user doesn't explicitly mention Docker but describes a… | [`docker/skills`](https://github.com/docker/skills) | `Apache-2.0` |
| [`dwl`](./skills/dwl/) | Complete dwl Wayland compositor and C hacking reference guides (skill_dwl.md & skill-C.md). | local | `MIT` |
| [`git-workflow`](./skills/git-workflow/SKILL.md) | Git workflow patterns including branching strategies, commit conventions, keeping history clean and readable, tidying local commits before… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`k8s-helm-charts`](./skills/k8s-helm-charts/SKILL.md) | Covers packaging and templating Kubernetes manifests with Helm — chart structure, values design and environment overrides, releases and rev… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`k8s-operations`](./skills/k8s-operations/SKILL.md) | Covers running workloads through Kubernetes's control loop — requests/limits, liveness/readiness/startup probes, reading describe/events to… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`kubernetes-patterns`](./skills/kubernetes-patterns/SKILL.md) | Kubernetes workload patterns, resource management, RBAC, probes, autoscaling, ConfigMap/Secret handling, and kubectl debugging for producti… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`linux-desktop-max-perf`](./skills/linux-desktop-max-perf/SKILL.md) | Audits and optimizes Linux desktop environments, Wayland/Hyprland configs, Quickshell QML/JS shells, Bash CLI/startup scripts, Python helpe… | local | `MIT` |
| [`linux-file-operations`](./skills/linux-file-operations/SKILL.md) | Linux file and directory operations | [`chaterm/terminal-skills`](https://github.com/chaterm/terminal-skills) | `Apache-2.0` |
| [`linux-log-management`](./skills/linux-log-management/SKILL.md) | Covers structured logging at scale — emitting JSON not prose, choosing sensible levels, sampling high-volume paths, setting retention again… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-network-security`](./skills/linux-network-security/SKILL.md) | Protects traffic and boundaries through segmentation, default-deny rules, egress control, and TLS everywhere, minimizing what's actually re… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-network-tools`](./skills/linux-network-tools/SKILL.md) | Linux network tools and diagnostics | [`chaterm/terminal-skills`](https://github.com/chaterm/terminal-skills) | `Apache-2.0` |
| [`linux-network-troubleshooting`](./skills/linux-network-troubleshooting/SKILL.md) | Covers diagnosing connectivity failures methodically, layer by layer, with the right tool per symptom — dig/nslookup for DNS, curl/openssl… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-nginx`](./skills/linux-nginx/SKILL.md) | Nginx configuration and optimization | [`chaterm/terminal-skills`](https://github.com/chaterm/terminal-skills) | `Apache-2.0` |
| [`linux-perf-profiling`](./skills/linux-perf-profiling/SKILL.md) | Finds where time, memory, and IO actually go inside a running system, using CPU and memory profilers, flame graphs, and the right choice be… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-perf-tuning`](./skills/linux-perf-tuning/SKILL.md) | Guides systematic performance work — measuring before changing, finding the actual bottleneck with the USE method (Utilization, Saturation,… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-process-management`](./skills/linux-process-management/SKILL.md) | Linux process management and control | [`chaterm/terminal-skills`](https://github.com/chaterm/terminal-skills) | `Apache-2.0` |
| [`linux-scheduled-jobs`](./skills/linux-scheduled-jobs/SKILL.md) | Covers cron and scheduled work done right — idempotency, preventing overlapping runs, monitoring for missed and failed runs, alerting on si… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-scripting-automation`](./skills/linux-scripting-automation/SKILL.md) | Covers writing operational scripts that survive contact with production — idempotency, real error handling and exit codes, structured loggi… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`linux-system-admin`](./skills/linux-system-admin/SKILL.md) | Linux system administration and monitoring | [`chaterm/terminal-skills`](https://github.com/chaterm/terminal-skills) | `Apache-2.0` |
| [`linux-user-permissions`](./skills/linux-user-permissions/SKILL.md) | Linux user and permission management | [`chaterm/terminal-skills`](https://github.com/chaterm/terminal-skills) | `Apache-2.0` |
| [`linux-wireguard-vpn`](./skills/linux-wireguard-vpn/SKILL.md) | WireGuard VPN server setup, peer configuration, key generation, split tunneling vs full tunnel routing, and remote access to a home network… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`sre-incident-response`](./skills/sre-incident-response/SKILL.md) | Runs a live incident from first alert to resolution — assigning clear roles, mitigating before diagnosing, setting severity, and communicat… | [`arjunprabhulal/devops-skills`](https://github.com/arjunprabhulal/devops-skills) | `MIT` |
| [`terminal-ops`](./skills/terminal-ops/SKILL.md) | Evidence-first repo execution workflow for ECC. Use when the user wants a command run, a repo checked, a CI failure debugged, or a narrow f… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |

## Video Generation, Animation & Editing

| Skill | Description | Source | License |
| :--- | :--- | :--- | :--- |
| [`cinematography`](./skills/cinematography/SKILL.md) | Design cinematic image and video prompts for genmedia. Use this for shot language, camera movement, lighting, lens choices, color grade, fi… | [`fal-ai-community/skills`](https://github.com/fal-ai-community/skills) | `MIT` |
| [`demo-video`](./skills/demo-video/SKILL.md) | Use when asked for a demo video, product walkthrough, feature showcase or GIF from screenshots or scene descriptions. Orchestrates playwrig… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`fal-video-generation`](./skills/fal-video-generation/SKILL.md) | Generate or transform a fal video clip. Use for image animation, reference video, extension, restyling or upscaling; use storyboard-to-shor… | [`fal-ai-community/skills`](https://github.com/fal-ai-community/skills) | `MIT` |
| [`fal-video-production`](./skills/fal-video-production/SKILL.md) | Coordinate fal short-ad production with per-shot picture, voice, music and final quality checks. Use when a finished ad with audio is reque… | [`fal-ai-community/skills`](https://github.com/fal-ai-community/skills) | `MIT` |
| [`ffmpeg`](./skills/ffmpeg/SKILL.md) | FFmpeg command recipes and flag reference for when the deliverable is command text, not a media file - a one-liner to paste into a terminal… | [`n0an/ffmpeg-skill`](https://github.com/n0an/ffmpeg-skill) | `MIT` |
| [`gemini-omni-flash-api`](./skills/gemini-omni-flash-api/SKILL.md) | Use this skill for generative video editing, text-to-video, image- and video-referenced video generation, first-frame-to-video, first-and-l… | [`google-gemini/gemini-skills`](https://github.com/google-gemini/gemini-skills) | `Apache-2.0` |
| [`manim-video`](./skills/manim-video/SKILL.md) | Build reusable Manim explainers for technical concepts, graphs, system diagrams, and product walkthroughs, then hand off to the wider ECC v… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`remotion-video-creation`](./skills/remotion-video-creation/SKILL.md) | Best practices for Remotion - Video creation in React. 29 domain-specific rules covering 3D, animations, audio, captions, charts, transitio… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`slack-gif-creator`](./skills/slack-gif-creator/SKILL.md) | Knowledge and utilities for creating animated GIFs optimized for Slack. Provides constraints, validation tools, and animation concepts. Use… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |
| [`storyboard-to-short-film`](./skills/storyboard-to-short-film/SKILL.md) | Turn a storyboard or shot list into a finished fal short film. Preserve character and scene continuity, render each shot, assemble picture… | [`fal-ai-community/skills`](https://github.com/fal-ai-community/skills) | `MIT` |
| [`video-editing`](./skills/video-editing/SKILL.md) | AI-assisted video editing workflows for cutting, structuring, and augmenting real footage. Covers the full pipeline from raw capture throug… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |

## Image Generation, Visual Design & UI/UX

| Skill | Description | Source | License |
| :--- | :--- | :--- | :--- |
| [`algorithmic-art`](./skills/algorithmic-art/SKILL.md) | Creating algorithmic art using p5.js with seeded randomness and interactive parameter exploration. Use this when users request creating art… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |
| [`baoyu-article-illustrator`](./skills/baoyu-article-illustrator/SKILL.md) | Analyzes article structure, identifies positions requiring visual aids, generates illustrations with Type × Style × Palette three-dimension… | [`JimLiu/baoyu-skills`](https://github.com/JimLiu/baoyu-skills) | `MIT` |
| [`baoyu-compress-image`](./skills/baoyu-compress-image/SKILL.md) | Compresses images to WebP (default) or PNG with automatic tool selection. Use when user asks to "compress image", "optimize image", "conver… | [`JimLiu/baoyu-skills`](https://github.com/JimLiu/baoyu-skills) | `MIT` |
| [`baoyu-cover-image`](./skills/baoyu-cover-image/SKILL.md) | Generates article cover images with 5 dimensions (type, palette, rendering, text, mood) combining 11 color palettes and 7 rendering styles.… | [`JimLiu/baoyu-skills`](https://github.com/JimLiu/baoyu-skills) | `MIT` |
| [`baoyu-diagram`](./skills/baoyu-diagram/SKILL.md) | Create professional diagrams with configurable dark/light theme via CSS custom properties. Use this skill whenever the user asks for any ki… | [`JimLiu/baoyu-skills`](https://github.com/JimLiu/baoyu-skills) | `MIT` |
| [`baoyu-image-gen`](./skills/baoyu-image-gen/SKILL.md) | AI image generation with OpenAI GPT Image 2.5, Azure OpenAI, Google, OpenRouter, DashScope, Z.AI GLM-Image, MiniMax, Jimeng, Seedream, Repl… | [`JimLiu/baoyu-skills`](https://github.com/JimLiu/baoyu-skills) | `MIT` |
| [`baoyu-infographic`](./skills/baoyu-infographic/SKILL.md) | Generate professional infographics with 21 layout types and 22 visual styles. Analyzes content, recommends layout×style combinations, and g… | [`JimLiu/baoyu-skills`](https://github.com/JimLiu/baoyu-skills) | `MIT` |
| [`canvas-design`](./skills/canvas-design/SKILL.md) | Create beautiful visual art in .png and .pdf documents using design philosophy. You should use this skill when the user asks to create a po… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |
| [`fal-prompting`](./skills/fal-prompting/SKILL.md) | Write prompts for a selected fal model family. Use for GPT Image, Kling and Happy Horse parameter-specific prompt craft; select an endpoint… | [`fal-ai-community/skills`](https://github.com/fal-ai-community/skills) | `MIT` |
| [`frontend-design`](./skills/frontend-design/SKILL.md) | Guidance for distinctive, intentional visual design when building new UI or reshaping an existing one. Helps with aesthetic direction, typo… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |
| [`gemini-api-dev`](./skills/gemini-api-dev/SKILL.md) | Use this skill when writing code that calls the Gemini API for text generation, multi-turn chat, multimodal understanding, image generation… | [`google-gemini/gemini-skills`](https://github.com/google-gemini/gemini-skills) | `Apache-2.0` |
| [`photo-editing`](./skills/photo-editing/SKILL.md) | Apply deterministic image corrections, crops, resizing and composition in Python. Use for pixel edits; semantic scene changes use fal edit… | [`fal-ai-community/skills`](https://github.com/fal-ai-community/skills) | `MIT` |
| [`theme-factory`](./skills/theme-factory/SKILL.md) | Toolkit for styling artifacts with a theme. These artifacts can be slides, docs, reportings, HTML landing pages, etc. There are 10 pre-set… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |

## Security, Testing, Meta-Skills & Writing

| Skill | Description | Source | License |
| :--- | :--- | :--- | :--- |
| [`e2e-testing`](./skills/e2e-testing/SKILL.md) | Playwright E2E testing patterns, Page Object Model, configuration, CI/CD integration, artifact management, and flaky test strategies. Use w… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`humanizer`](./skills/humanizer/SKILL.md) | Rewrite AI-sounding text so it reads like the writer without changing what it says. Use when editing or reviewing prose for AI tells: not-X… | local | `MIT` |
| [`mcp-builder`](./skills/mcp-builder/SKILL.md) | Guide for creating high-quality MCP (Model Context Protocol) servers that enable LLMs to interact with external services through well-desig… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |
| [`security-review`](./skills/security-review/SKILL.md) | Security review checklist and patterns for adding authentication, handling user input, managing secrets, creating API endpoints, or impleme… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`skill-creator`](./skills/skill-creator/SKILL.md) | Create new skills, modify and improve existing skills, and measure skill performance. Use when users want to create a skill from scratch, e… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |
| [`skill-security-auditor`](./skills/skill-security-auditor/SKILL.md) | Use before installing any skill or plugin from an untrusted source, or when asked if a skill is safe. Scans scripts, SKILL.md and dependenc… | [`alirezarezvani/claude-skills`](https://github.com/alirezarezvani/claude-skills) | `MIT` |
| [`web-perimeter-owasp-2025-audit`](./skills/web-perimeter-owasp-2025-audit/SKILL.md) | Passive, non-destructive web perimeter security auditing mapped to OWASP Top 10:2025 surface leads, CDN Unkeyed Header Web Cache Poisoning… | [`affaan-m/everything-claude-code`](https://github.com/affaan-m/everything-claude-code) | `MIT` |
| [`webapp-testing`](./skills/webapp-testing/SKILL.md) | Toolkit for interacting with and testing local web applications using Playwright. Supports verifying frontend functionality, debugging UI b… | [`anthropics/skills`](https://github.com/anthropics/skills) | `Apache-2.0` |

## Maintenance & Validation

- **Sync / update skills from upstream:**
  ```bash
  python3 scripts/sync-skills.py
  ```
- **Validate frontmatter, links, licenses, and run security checks:**
  ```bash
  python3 scripts/validate-skills.py
  ```

See [SOURCES.md](./SOURCES.md) for pinned commit SHAs and full per-skill license attribution.
