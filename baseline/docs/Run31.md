# Editing a shape with ChatGPT and Xel

[User guide](../README.md) · [Run 31 results](Run31-results.md) · [Run 30 baseline](Run30-results.md) · [Geometry implementation](../native/sculpt.py) · [Comparison inputs](../tests/briefs31.json)

## Start with a visible problem

> Make the outer shell feel less bulky. Leave the mounting holes, pivot clearance and the bottom 6 mm alone. Show me the same view before and after the edit, plus a section where you removed material.

ChatGPT can name a region and draw a replacement profile, change sections along a curved path, add or cut a local solid, or change the spacing and depth of surface details. Xel builds the change and checks it against the specified limits. The stored form definition matters. An imported solid has no inferred editable sketch history.

Open **Design** and choose **Inspect sections** in Shape review on a refined design. Check these three things.

1. Look at the assembled STEP from several angles. The reference overlay is a separate view. It can expose a changed camera or a missing opening.
2. In the lower middle of the inspection sheet, compare the source exterior in orange with the locally edited exterior in teal. Both use the selected candidate's dimensions. The colours isolate the local operation within one revision. Gold marks protected boxes that cross this section.
3. The lower right section comes from the reopened assembly. Check whether cuts and adjacent parts changed the result. Inspect the part in motion and in a slicer before relying on the fit.

Pin important dimensions in **Edit brief**. Ask ChatGPT to keep the current revision, identify the largest remaining defect and propose one change. Review the rebuilt assembly before choosing it. Preserve an earlier revision if the change solves one problem but creates another.

## What runs where

ChatGPT interprets the request, prepares the controls and reviews the images it receives. Xel runs the CAD operations and checks locally. A stored request can be replayed after the engines are installed. New GPT judgement requires ChatGPT connectivity and is subject to existing account limits. No AI API key or separate paid inference service is required.

## Data contract for a local edit

The assembly study takes the usual exterior plan plus an optional `sculpt` object. Units are millimetres and degrees. The following fragment illustrates a closed cutting profile through an existing mounted form named Shell. The form name, position, permitted region and section must be chosen from the actual project.

```json
{
  "sculpt": {
    "source": "user",
    "effect": "Open a rounded vent without touching the base",
    "evidence": "Check the front contour and horizontal section",
    "uncertainty": "The surrounding wall needs a slice check",
    "axis": "Z",
    "section": 12,
    "locks": [[-20,-20,0,20,20,6]],
    "edits": [{
      "name": "Shell",
      "zone": [-9,-21,7,9,21,19],
      "mode": "cut",
      "tool": {
        "type": "profile31",
        "origin": [0,20,12],
        "x": [1,0,0],
        "normal": [0,-1,0],
        "height": 40,
        "start": [-6,-3],
        "edges": [
          ["line",[6,-3]],
          ["arc",[8,0],[6,3]],
          ["bezier",[3,5],[-3,5],[-6,3]],
          ["arc",[-8,0],[-6,-3]]
        ]
      }
    }]
  }
}
```

- The study returns feature IDs, parent part names, section data and bounds for mounted forms. Supply an edit ID for an exact match to the input form. A changed form requires a fresh selection. Keep the saved parent envelope and current project revision for corrections.
- Use `set.sections` with row and column keys to change isolated station values. Each station contains centre X, Y, Z, two radii and twist. Avoid overwriting a dimension already controlled by the active search. Use a transported normal frame for a curved guide. Existing skin controls support cage offsets, relief bands and smoothing.
- Planar edges take an endpoint for a line, through and end points for an arc, two handles and an endpoint for a cubic Bézier, or interpolation points for a spline. Close the chain explicitly. The local axes determine the plane and extrusion direction.
- The edit modes are reshape, add, cut and replace. Added or cut material must leave a valid connected solid. A zone restricts the changed volume. Protected boxes compare the original and modified exterior solid locally. The assembly's empty spaces, gauges and motion constraints are separate checks.
- Use `probes` with part, start, end and mode. Empty and solid probes check access and material along the specified segment. A wall probe also takes a minimum length in `min`. Crossing lengths on one line cannot establish a global minimum thickness.
- The report includes the reopened STEP hash, number of solids, checked probes, volume differences, selected construction and view information. The section plot is sampled from the STEP tessellation. Use an exact solid section to verify precision dimensions. The manufacturing archive includes Geometry.png alongside the fitted model and one multi-plate 3MF.

## Link dimensions

Use named quantities when spacing or depth depends on another value. For example, a 48 mm span split into six equal intervals gives an 8 mm pitch. This is data for the local expression resolver.

```json
{
  "span": {"value":48, "unit":"mm", "bounds":[24,80]},
  "count": {"value":6, "unit":"count", "bounds":[2,12]},
  "pitch": {"expr":["/","span","count"], "unit":"mm", "bounds":[6,12]}
}
```

Put this map under `sculpt.dimensions`. Use `{"dim":"pitch"}` in a millimetre field of an edit. The dependency graph supports addition, subtraction, multiplication and division. Bounds, units, count integrality and cycles are checked before geometry is built. Both operands must be named. There are no executable strings. Values resolve at the start of the study. A value does not automatically track a variable that the search changes later.

## Correct a saved revision

1. Read the original envelope and source forms. Set `parent` to its asset ID. Carry forward protected boxes, probes and reserved spaces. Preserve the reference views, scale, camera and source geometry. For a different pose create a new baseline. Retain the old score.
2. Examine **Inspect sections**. Expand the sampled STEP sections and check the neighbouring planes. In views with a reference, **Where the views differ** ranks visible components by excess outline and internal edge discrepancies. Missing pixels may have no visible owner. Confirm the proposed surface from another view.
3. Set `sculpt.round` to the next integer from 1 to 3. Include `sculpt.critique` with `step` and `image` IDs from the parent geometry, a visible `defect` and a `prediction`. Supply the cumulative edit list against the source forms. Submit the new envelope on the same project and base revision. A changed parent or mismatched inspection sheet blocks that correction.
4. Save the best valid revision and retain rejected evidence. Evaluate the new render separately. Changing a preview or receiving a higher outline score does not authorize an aesthetic pass.

## How to read the tests

The initial production code was frozen at [a86be60](https://github.com/ManethonSega/Xel-3D-Studio/commit/a86be60c5ab987437a36ba18fd6c1f8ad65c99a1). The three additional briefs were supplied [after that freeze](https://github.com/ManethonSega/Xel-3D-Studio/commit/84da5b8cbd11704f1ff04b30b7cdb261e2649d68). The swivel test subsequently included the stationary dial in its comparison envelope. The Windows UI test was corrected to close one dialog before interacting with another. Neither correction changed the executable. During the initial trials, a failed lamp surface prompted a change to the requested taper. Linked dimensions, parent checks and discrepancy reporting were added in [the final build](https://github.com/ManethonSega/Xel-3D-Studio/commit/4b7edd58ca4cfd4c708a4c009e949fef2720b5d6). All trial groups were then launched again. The three transfer briefs were already known at this point.

The original 38 trials include 20 controlled product cases, three additional artwork jobs, nine gallery benchmarks and six transfer cases. The new comparison adds five Replicate (R), five scalar-only Reinterpret (S) and five geometry-edit Reinterpret (G) trials. Three more exercises use new briefs. The regression and comparison groups share products, yielding 56 trials across 26 distinct briefs.

Each new comparison starts with eight studies. The scalar and geometry arms use the same search settings, views and functional fixtures. Up to three candidates survive. The number of actual fits depends on validity and diversity. Reconstruction can attempt additional corrections. Recorded GPT inputs in the test directory are supplied by the test client. No GPT service runs on the Windows runners.

A passing software trial means the client completed the checks specified for it. A reconstruction can still say Rebuild and a creative design can still be awaiting visual review. Compare the finished parts under identical lighting before looking at colour renders. An internal visual assessment with prior exposure cannot establish independent user preference.
