# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary audience (inferred from the War Room and lifecycle contracts): engineering
operators and maintainers coordinating agent teams through planned, reviewed
delivery. They monitor progress, inspect plans and evidence, resolve blocked work
and decide when to authorize actions. Familiarity with repositories, branches,
dependencies and technical review is assumed. Individual accessibility needs
and audience demographics are open.

## Product Purpose

Cascade coordinates engineering work through epics, features and tasks. The
War Room makes local agent activity, plans, architecture, review, dependency
readiness and recovery inspectable. Success means operators can understand the
current state and make an informed decision with the exact evidence and authority
needed for that action.

## Positioning

Persistent planning and bounded implementation teams share revision-bound work
records and architecture. Human approval and forge review remain part of the
delivery workflow. Repository and provider choices are explicit.

## Operating Context

The War Room is an operational web interface for inspecting boards, plans,
agent messages, architecture, dependency evidence and recovery. Operators move
between detailed evidence and the action that the evidence supports. Long
identifiers, paths, revisions, package metadata and failure output matter.

## Capabilities and Constraints

Preserve lifecycle, review, dependency authorization and operator-control
semantics. Clearly distinguish informational package metadata, permission,
verification and readiness. Maintain established project ownership and
revision-pinned architecture review. See [architecture](DESIGN.md) and the
[War Room design](cascade/war_room/DESIGN.md).

## Brand Commitments

Retain the CascadeCode / War Room identity and incumbent operational visual
system. Voice (inferred from existing labels and messages): direct, factual,
concise, with domain terminology and actionable recovery guidance. Use explicit
status and action labels that describe the affected work.

## Evidence on Hand

The [War Room implementation](cascade/war_room/) and
[local operation guide](README.md) establish capabilities and vocabulary.
The [visual specification](cascade/war_room/UI-DESIGN.md) records observed
interface tokens and guidance.

## Product Principles

- Make the state of work and the evidence behind it inspectable.
- Keep authority and consequences explicit at decision points.
- Preserve technical precision while grouping detail for efficient review.
- Keep interaction and feedback consistent across views of the same work.

## Accessibility & Inclusion

Preserve keyboard operation and visible focus, readable contrast, text status
alongside color, and responsive access to evidence and controls. Assess actual
rendered states and interaction for each change. A specific conformance level
has not been established.
