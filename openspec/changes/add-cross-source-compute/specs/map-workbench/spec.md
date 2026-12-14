# Spec Delta

## Purpose

Adds compute features to the map workbench once the compute endpoints exist: expression editing,
derived layers and value inspection.

## ADDED Requirements

### Requirement: Expression editing
The UI SHALL provide an expression editor with variables bound to catalog layers, inline validation
errors from the backend, a live result layer, and saving as a derived layer.

#### Scenario: Invalid expression
- **WHEN** the user types an expression with an unknown function
- **THEN** the editor shows the backend's error and the previous result stays on the map

### Requirement: Inspection
The UI SHALL show input and result values when the user clicks the map, and summary statistics
with a histogram for a polygon the user draws.

#### Scenario: Click to inspect
- **WHEN** the user clicks a point with an expression layer visible
- **THEN** a popup lists each variable's value and the result

### Requirement: Expressions in shared state
The UI SHALL include expressions and their bindings in the shared URL state.

#### Scenario: Open a shared expression link
- **WHEN** another person opens a workbench URL that contains an expression layer
- **THEN** they see the same expression result, with attributions for every input source
