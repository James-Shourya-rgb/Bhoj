# Bhoj | Winter Hacks 2026

Fog delays the baraat, but the kitchen has already started cooking. How many portions should the caterer prepare now, and can the available stations finish in time?

Bhoj combines dish-level XGBoost estimates with live guest check-ins and recorded consumption. It suggests batches by cooking station, flags missed deadlines, and compares projected surplus with the original plan. The demo uses synthetic wedding data.

**[Credits and disclosure](CREDITS.md)**

## Run the AWS demo

On Windows, install Python 3.11 and Java 21, then launch **Start-AWS.cmd**. The first run needs internet to install Boto3 and download Amazon DynamoDB Local from AWS. Allow time for Java startup. The launcher opens a loopback dashboard. Close it with Ctrl+C in the console. Use fictional data on a trusted machine. DynamoDB Local is for development and does not enforce AWS authentication.

Alternatively, from the repository root with Python and Java on PATH run

    python -m pip install -r requirements.txt
    python verify_aws.py
    python aws_local.py --open

The web server uses the open-source AWS SDK for Python (Boto3) to create the BhojEvents table, retrieve the active reception with consistent reads, and write updates conditionally on the previous revision. Click **AWS DynamoDB Local** at the top of the dashboard, then **View read result**. Redeem a pass and compare the revision and count. The local database persists in .runtime/ddb. The verification script uses a separate, ephemeral database. No AWS credentials or paid services are required for this path.

The optional Lambda deployment is unverified. Start-Bhoj.cmd runs a separate offline SQLite fallback. Data does not sync between modes.

![Bhoj dashboard with the cooking schedule](preview.png)


## Two-minute demo

1. Open the simulated 7:30 PM reception. 315 guests have checked in. The model expects 427. Inventory shows the original XGBoost estimate beside the live estimate adjusted for arrivals and consumption.
2. Show the five batches due at 8:15 PM. Two stations put the final batch 25 minutes behind. Choose Edit conditions & stations, set five stations, and recalculate. Show how the same food can now be ready on time. Change the baraat delay to 60 minutes and compare the XGBoost column.
3. Camera scanning requires a supported BarcodeDetector browser or local OpenCV. Use Guest check-in and View QR passes. Save one pass or redeem it directly. Try BHOJ-001 again to show duplicate rejection. Simulate 15 minutes to advance the service clock.
4. Use Log ready only once a batch is actually complete. In Kitchen inventory, log diners first and portions served second. Edit plan & costs to change the reference quantities, variable costs and portion weights.
5. Close event & log waste records discarded portions separately from leftovers. Closing freezes edits. Manage event replaces the single stored wedding including any closure records. Restore demo resets everything.

## Integration and credit

The original Phase 4 sources, synthetic dataset, model and reports are under team/bhoj. The team built the synthetic wedding pipeline, XGBoost estimator, arrival simulator, batch scheduling logic, FastAPI endpoints and Streamlit prototype.

The combined contribution connects that model to a custom web interface, QR passes, SQLite persistence, Bayesian attendance updates, kitchen stock changes, editable winter conditions, deadline warnings, cost and discarded-food tracking, and AWS packaging. The combined server replaces the need to run FastAPI and Streamlit separately. The original prototype is retained for comparison.

- convert.py reads numeric tree arrays from the supplied snapshot without executing pickle instructions. It rebuilds scaling and category order from training events and verifies every saved prediction before exporting forest.json. This converter is specific to the supplied snapshot.
- inference.py runs all 300 trees. Nine tests include a comparison against 2,043 saved predictions. Matching the report checks conversion fidelity only.
- model.py compares early, typical and late arrival patterns. It converts predicted servings to a per-diner rate using 85% expected attendance and gives it the weight of 80 diners. Observed servings update this estimate. These weights are assumptions. Conditions affect XGBoost demand, while the attendance curve responds to logged arrivals. Small weddings below 150 invitations scale a 150-person prediction.
- planner.py adapts Phase 4 priority and station assignment to schedule backwards from a shared deadline. It enforces illustrative maximum waits for newly planned batches and flags late finishes. Recipes are editable in code. This heuristic assumes idle stations, no in-progress batches and no time needed between jobs. It does not guarantee an optimal schedule or verify food safety.
- Costs compare planned portions with stock already prepared plus all recommended batches. Surplus uses identical estimated demand for both plans. The default example projects INR 7,320 below plan and 25.15 kg less surplus. These are synthetic scenarios. Discarded weight comes from entered counts and assumed portion weights.

## Verification and limitations

Run python -m unittest and optionally python smoke.py with Chrome, playwright, pillow and opencv-python. The latter uses a temporary database. Run python benchmark.py for the separate synthetic attendance benchmark. The displayed range is illustrative.

train_grouped.py adapts the team training code to choose the model by grouped validation on training events before scoring the winner on held-out weddings. It needs the team training dependencies with pandas 2.2 or newer. It writes separate models and reports. The live dashboard uses the original converted snapshot. No retraining is required.

The demo supports one event, four dishes, up to 500 invitations and a manually stepped dinner clock. IDs are sequential demo passes. The local server is loopback only. Data refreshes every eight seconds outside dialogs. Use fictional data. Model and cost assumptions need real caterer validation.

## Optional cloud deployment

Run python package_aws.py to rebuild Bhoj-AWS.zip. For an authorized AWS account with SAM CLI and Bash, extract this smaller archive and run bash deploy.sh in the selected region. The script checks identity, validates the template, requests a private staff key, deploys the bhoj-demo stack and checks its page and API. Lambda serves assets and an application-key protected API. DynamoDB stores one event. The public endpoint can incur charges. Use a unique random staff key and sample data. Remove the stack with sam delete --stack-name bhoj-demo and check logs, storage and retained resources. Cloud deployment has not been verified.
