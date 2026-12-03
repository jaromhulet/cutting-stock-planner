
from collections import Counter

import pulp
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse


app = FastAPI()


def get_cut_patterns(cuts, stock_length, kerf=0):
    """
    Generate maximal cutting patterns that fit within the stock length.
    Kerf is the amount of material lost for each cut.
    """

    oversized_cuts = [
        cut for cut in set(cuts)
        if cut + kerf > stock_length
    ]

    if oversized_cuts:
        raise ValueError(
            f"Cut length(s) {sorted(oversized_cuts)} plus kerf of "
            f"{kerf} exceed the stock length of {stock_length}."
        )

    cut_lengths = sorted(set(cuts))
    patterns = []

    def generate(index, remaining, pattern):
        if index == len(cut_lengths):

            # Only save patterns where no additional cut can fit
            if pattern and all(
                cut + kerf > remaining
                for cut in cut_lengths
            ):
                patterns.append(pattern.copy())

            return

        cut_length = cut_lengths[index]

        # Each cut consumes its length plus the kerf
        max_cuts = int(
            remaining // (cut_length + kerf)
        )

        for n in range(max_cuts + 1):
            pattern.extend([cut_length] * n)

            generate(
                index + 1,
                remaining - n * (cut_length + kerf),
                pattern
            )

            for _ in range(n):
                pattern.pop()

    generate(0, stock_length, [])

    return patterns


def solve_cutting_stock(cuts, cut_patterns):
    """
    Solve the cutting stock problem and generate cutting instructions.
    """

    required_cuts = Counter(cuts)

    problem = pulp.LpProblem(
        "Cutting_Stock_Problem",
        pulp.LpMinimize
    )

    pattern_vars = [
        pulp.LpVariable(
            f"x_{i + 1}",
            lowBound=0,
            cat=pulp.LpInteger
        )
        for i in range(len(cut_patterns))
    ]

    # Minimize the number of stock pieces
    problem += pulp.lpSum(pattern_vars)

    # Create one constraint for each required cut length
    for cut_length, required_quantity in required_cuts.items():
        problem += (
            pulp.lpSum(
                pattern.count(cut_length) * pattern_vars[i]
                for i, pattern in enumerate(cut_patterns)
            )
            >= required_quantity,
            f"Cut_Length_{cut_length}"
        )

    problem.solve()

    if pulp.LpStatus[problem.status] != "Optimal":
        raise ValueError(
            f"Unable to find an optimal solution. "
            f"Solver status: {pulp.LpStatus[problem.status]}"
        )

    pattern_counts = {
        tuple(pattern): int(pattern_vars[i].value())
        for i, pattern in enumerate(cut_patterns)
        if pattern_vars[i].value() > 0
    }

    cuts_produced = {}

    for cut_length in required_cuts:
        cuts_produced[cut_length] = int(
            sum(
                pattern.count(cut_length) * pattern_vars[i].value()
                for i, pattern in enumerate(cut_patterns)
            )
        )

    # Create human-readable cutting instructions
    instruction_parts = []
    stock_number = 1

    for pattern, quantity in pattern_counts.items():

        pattern_description = " and ".join(
            f"{count} cut{'s' if count != 1 else ''} of length {cut_length}"
            for cut_length, count in Counter(pattern).items()
        )

        for _ in range(quantity):
            instruction_parts.append(
                f"Cut piece {stock_number} into {pattern_description}"
            )
            stock_number += 1

    cutting_instructions = (
        f"Buy {int(pulp.value(problem.objective))} pieces of stock.\n\n"
        + "\n".join(instruction_parts)
        + "."
    )

    return {
        "objective_value": int(pulp.value(problem.objective)),
        "pattern_counts": pattern_counts,
        "cuts_produced": cuts_produced,
        "cutting_instructions": cutting_instructions,
        "solver_status": pulp.LpStatus[problem.status]
    }


# --------------------------------------------------
# HTML UI
# --------------------------------------------------

def create_html(result=None, error=None):
    result_html = ""

    if error:
        result_html = f"""
        <div class="error">
            <strong>Error:</strong> {error}
        </div>
        """

    elif result:
        result_html = f"""
        <div class="result">
            <h2>Cut Plan</h2>
            <pre>{result["cutting_instructions"]}</pre>
        </div>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cutting Stock Planner</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 700px;
                margin: 40px auto;
                padding: 20px;
            }}

            h1 {{
                margin-bottom: 30px;
            }}

            label {{
                display: block;
                margin-top: 15px;
                margin-bottom: 5px;
                font-weight: bold;
            }}

            input {{
                width: 100%;
                padding: 10px;
                box-sizing: border-box;
                font-size: 16px;
            }}

            button {{
                margin-top: 25px;
                padding: 10px 20px;
                font-size: 16px;
                cursor: pointer;
            }}

            .result {{
                margin-top: 30px;
                padding: 20px;
                background: #f5f5f5;
                border-radius: 5px;
            }}

            .error {{
                margin-top: 30px;
                padding: 15px;
                background: #ffe5e5;
                border-radius: 5px;
            }}

            pre {{
                white-space: pre-wrap;
                font-family: Arial, sans-serif;
                line-height: 1.6;
            }}

            .example {{
                color: #666;
                font-size: 14px;
            }}
        </style>
    </head>

    <body>

        <h1>Cutting Stock Planner</h1>

        <form method="post" action="/create-plan">

            <label for="stock_length">
                Stock Length
            </label>

            <input
                type="number"
                id="stock_length"
                name="stock_length"
                step="any"
                required
            >

            <label for="cut_list">
                Cut List
            </label>

            <input
                type="text"
                id="cut_list"
                name="cut_list"
                placeholder="2, 2, 3, 4"
                required
            >

            <div class="example">
                Example: 2, 2, 3, 4, 4, 5
            </div>

            <label for="kerf">
                Kerf (Material Lost Per Cut)
            </label>

            <input
                type="number"
                id="kerf"
                name="kerf"
                value="0"
                min="0"
                step="any"
                required
            >

            <div class="example">
                Amount of material removed by each cut. Default: 0.
            </div>

            <button type="submit">
                Create Cut Plan
            </button>

        </form>

        {result_html}

    </body>
    </html>
    """


# --------------------------------------------------
# FastAPI Routes
# --------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home():
    return create_html()


@app.post("/create-plan", response_class=HTMLResponse)
def create_plan(
    stock_length: float = Form(...),
    cut_list: str = Form(...),
    kerf: float = Form(0)
):
    try:
        if stock_length <= 0:
            raise ValueError(
                "Stock length must be greater than zero."
            )

        if kerf < 0:
            raise ValueError(
                "Kerf must be greater than or equal to zero."
            )

        # Convert comma-separated input into a list of numbers
        cuts = [
            float(x.strip())
            for x in cut_list.split(",")
            if x.strip()
        ]

        if not cuts:
            raise ValueError(
                "Please enter at least one cut length."
            )

        if any(cut <= 0 for cut in cuts):
            raise ValueError(
                "All cut lengths must be greater than zero."
            )

        # Generate possible cutting patterns, accounting for kerf
        cut_patterns = get_cut_patterns(
            cuts,
            stock_length,
            kerf
        )

        # Solve the optimization problem
        result = solve_cutting_stock(
            cuts,
            cut_patterns
        )

        return create_html(result=result)

    except ValueError as e:
        return create_html(error=str(e))
