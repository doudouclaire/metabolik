# Manual

## Getting started

The calculator assesses the **material metabolism** of a district: the **stocks** of materials it contains (in tonnes) and the **annual flows** that pass through it (in tonnes per year).

On the left of the screen, an interface to fill in; on the right, the totals and the Sankey diagram. Everything updates half a second after your last keystroke.

1. On arrival, the home example, “Noisy-Champs”, is loaded: all the boxes are filled in. A second example, “République”, can also be loaded from the drop-down menu. These two examples are the ones used in the scientific article that came out of the project (see About).
2. Change a value, for example the number of residents: the totals and the Sankey move.
3. To calculate the metabolism of a new district, click **“Start from an empty district”**. The “Your district” boxes are then empty and must be filled in.

## The interface

- **Your district**: the data specific to your district or new urban development project (population, built floor areas, green spaces…). They are all required.
- **Reference parameters**: regional, national and literature values (lifetimes, masses per resident, waste treatment…). They are prefilled from Noisy-Champs and République, in grey, at the end of the list; you can change all of them.

The unit is written next to each box. **Shares and rates** are typed as percentages, from 0 to 100.

Some boxes show a value that the model sets itself; you can replace it by typing another value, and the **⋯** menu offers “Go back to the reference value”. A box marked “not applied” is read-only: the model does not take it into account.

## Box status rules and calculation constraints

| What you do | What the tool records |
| --- | --- |
| Type a number | a declared value (nothing is shown) |
| Leave the box empty | “not filled in”: never 0 |
| Type 0 | an explicit zero, a real value (the ⋯ menu offers “Justify the zero…”, optional) |
| ⋯ “I don't know this value” | “unknown” |
| ⋯ “It is an estimate…” | “estimated”; the estimation method is required |
| ⋯ “Source and comment…” | a source and a comment, both optional |

**Central rule:** the tool never replaces missing data with zero or with a value of its own choosing. If a required value is empty or unknown, the district is **“not computable”**, and the page names the boxes concerned, which are highlighted.

Some series of boxes (shares) divide a whole and must add up to exactly 100 %:

- the material shares of a building type;
- the renewal of a use (maintenance, repurposing, demolition);
- the waste destinations of a material (incinerated, landfilled, exported).

Otherwise, the page says so before the calculation, giving the sum it found. The sum is exact: 33.33 + 33.33 + 33.33 is rejected, 33.33 + 33.33 + 33.34 is accepted.

Production without a building is rejected too: industrial production with a zero industrial floor area, or animals raised without an agricultural building.

In the English version, use a point for decimals (0.5); a comma is refused, because “1,250” would mean one thousand two hundred and fifty.

## Material shares by use

For each use (collective housing, individual housing, commercial and public), you enter the share of each main building material, building by building: dressed stone (or millstone), brick, concrete, wood. Industrial and agricultural buildings are automatically built in concrete in this version of the engine.

Example: a district has 10 collective housing buildings in concrete, totalling 60,000 m², and 5 buildings in brick, totalling 40,000 m². The total floor area of collective housing is 100,000 m². The concrete share is 60 % and the brick share 40 %.

Only the **floor area** counts, not the number of buildings.

## Renewal of the building stock

For each use (residential, commercial and public, industrial, agricultural buildings) and for infrastructure, three boxes describe what happens to the existing stock. Together they make **100 %**.

- **Maintenance:** the building stays in place and is maintained. Each year it loses a small part of its materials, replaced as it wears out. The shorter the lifetime, the larger that part.
- **Conversion:** the building is kept but transformed or refurbished, for example offices converted into housing. The works produce waste: **20 % of the building's material by default**. The other 80 % stays in the stock. This percentage can be changed in the reference parameters (“Share of the stock discarded during a conversion”).
- **Demolition:** the building disappears. All of its material leaves the stock and becomes waste.

The calculator does not move floor area from one use to another. In a conversion scenario, also enter the new floor areas of each use, in addition to the conversion share.

The diagnosis of an existing district, without a project, counts 100 % maintenance. Infrastructure has only two boxes, maintenance and demolition: a road is not converted.

## Maintenance condition

It is set separately for each use, with three levels: **high**, **medium**, **low**. It applies only to the share under maintenance. Poorer maintenance shortens the lifetime of the stock, so it renews itself faster.

- **High:** lifetime unchanged; reference maintenance flow.
- **Medium:** lifetime reduced by 10 %; about 11 % more material per year.
- **Low:** lifetime reduced by 20 %; 25 % more material per year.

No default value is offered: the choice is yours, based on what you know of the site.


## Scenarios

The **“+ Add scenario A”** button creates a copy of the existing district, which you then modify. A second scenario, B, also starts from the existing district, never from A.

- A modified box is highlighted and shows “before: …”; the **↺** button gives it back the value of the existing district.
- A scenario's name is required and must differ from the other one's; the description is optional.
- In a scenario, a box you empty keeps its previous value: type a value, or use ↺.
- Changing district erases the scenarios, after confirmation.

## Compare

The **Compare** tab appears as soon as there is a scenario. For stocks, then for flows, it shows: the totals, the differences (by material, by use, and by waste destination for flows), the breakdown in %, then the Sankey diagrams.

- The differences are the model's: the page calculates none of them.
- An unknown difference is written “unknown”. Lines without a difference are hidden, and their number is given.
- The bar axes are in kilotonnes (kt).
- With two scenarios, the **“Existing, A and B”** choice places all three side by side.
- **“Additional analyses”** gives circularity indicators and a stock / flow chart (renewal indices).

## Reading a Sankey diagram

Each band is a flow of material: the thicker it is, the larger the tonnage, on the same scale for the whole diagram. It reads **from raw materials, on the left, to waste treatment, on the right**. A click on the drawing, or on the magnifying glass, enlarges it; a second click shows it at actual size, and you can move it by dragging.

## Exporting results

Two exports are available for districts started from an empty district.

- **PDF report** (button to the right of the tabs): your browser's print window opens; choose “Save as PDF”, on A4 paper. The report gathers the values entered for your district, the reference parameters you have changed, the totals and the Sankey diagram of the existing district and of each scenario, the comparisons and the additional analyses. It is written in the language displayed.
- **Sankey diagram in SVG format** (“SVG” button on each diagram): a vector image, which you can enlarge without loss of quality and edit in drawing software.

The files are prepared for you, in your browser. The calculator does not save your study: export your results before closing or reloading the page.

## Frequently asked questions

**Why is my district “not computable”?**

A required value is empty or unknown, or a series of shares does not add up to 100 %. The message names the boxes to fill in.

**Is my data kept?**

No: the server calculates and forgets. See the *Privacy* page.

**Why are a zero and an empty box different?**

A zero is information (“there is none”); an empty box is an absence of information. Mixing them up would distort the calculation.

**Are the reference values those of my district?**

No: they are regional and literature values, prefilled from Noisy-Champs and République. Replace them if you have better ones.

**Why can't I download a report with the République and Noisy-Champs data?**

These two districts are examples, taken from the scientific article (see *About*): they are there to help you discover the calculator. Exporting (PDF report and SVG Sankey diagrams) is reserved for your own studies. It remains blocked for any study started from these two examples. To export your results, click “Start from an empty district” and enter your data.
