# ShiftProof

**One cancellation. Can both stations still open?**

ShiftProof turns a volunteer's cancellation message into a coverage proposal. It shows the evidence for the cancellation, who would move where, and which stations compete for the same qualified volunteers if a gap remains.

The demo is set at a fictional community meetup at the AWS re:Invent 2026 Builder Loft. The volunteer names and staffing plan are invented. [AWS Builder Loft event context](https://builder.aws.com/content/3MhT3Ay28o379XcdED9twgXP4Uf/next-stop-las-vegas-inside-the-aws-builder-loft-at-reinvent-2026)

## Demo locally

Requires Python 3.12, [uv](https://docs.astral.sh/uv/), and a running [Ollama](https://ollama.com/) server. Start it with `ollama serve` if it is stopped.

```sh
ollama pull qwen3:4b
uv sync --locked --extra local --python 3.12
uv run --locked --extra local python -m shiftproof examples/builder-loft.json --local
uv run --locked --extra local python -m shiftproof examples/short-staffed.json --local
```

1. **Show the handoff.** Sam says they're stuck at the Venetian and will miss the Builder Loft shift. Moving Maya to the demo table would leave check-in open.
2. **Show the swap.** Maya takes the demo table and Jordan takes check-in. Coverage goes from one of two stations after the cancellation to two of two.
3. **Show a genuine shortage.** In the second handoff Jordan also cancels. Maya qualifies for both stations but can cover only one. The report identifies both competing stations and the one-person shortage.

Use `--json` for the full report. Edit the example roster and message to try a different event. Include the volunteers available to work the specified time block, including the original assignees who may cancel. Use distinct names and a station-specific skill label. For simultaneous seats at the same station, give the seats distinct names.

## How it works

```mermaid
flowchart LR
    In[Coordinator handoff and roster] --> Lambda[AWS Lambda]
    Lambda --> Agent[Strands agent]
    Agent <-->|Interpret handoff| Bedrock[Amazon Bedrock Nova Lite]
    Agent --> Tool[Verify coverage tool]
    Tool --> Out[Coverage proposal and evidence]
```

Strands resolves the handoff to roster names and cites verbatim excerpts. For ambiguous messages, it can ask for clarification. The tool validates that each quoted excerpt occurs in the handoff and contains the named volunteer. The coordinator reviews the model's interpretation against those excerpts.

The roster tool solves a minimum-cost maximum matching. It first fills as many stations as possible, then preserves as many original assignments as possible. Each volunteer can cover one station and must have the required skill. For an uncovered station, the tool follows possible swaps to identify a group of stations with fewer qualified available people than seats. The application returns the tool's actual report and ends the agent turn after a valid result.

The same tool and input schema work with one simultaneous shift at a school fair, a food pantry, or a small conference. The prototype assumes availability and training are already recorded. It produces proposals for human review.

## Deploy to AWS

The CloudFormation template creates an IAM-invoked Lambda function and grants its execution role permission to invoke Amazon Nova Lite through Bedrock in the same region. The S3 bucket stores the code artifact. Use an existing private artifact bucket in `us-east-1` and an AWS profile with deployment and invocation permissions.

```sh
./build-lambda.sh

ARTIFACT_BUCKET=your-private-us-east-1-artifact-bucket
ARTIFACT_KEY="shiftproof/$(shasum -a 256 build/shiftproof.zip | cut -d ' ' -f 1).zip"
aws s3 cp build/shiftproof.zip "s3://${ARTIFACT_BUCKET}/${ARTIFACT_KEY}" --region us-east-1

aws cloudformation deploy --template-file template.yaml \
  --stack-name shiftproof --region us-east-1 --capabilities CAPABILITY_IAM \
  --parameter-overrides ArtifactBucket="$ARTIFACT_BUCKET" ArtifactKey="$ARTIFACT_KEY"

FUNCTION_NAME="$(aws cloudformation describe-stacks --stack-name shiftproof \
  --region us-east-1 --query 'Stacks[0].Outputs[?OutputKey==`AgentFunctionName`].OutputValue | [0]' \
  --output text)"
aws lambda invoke --function-name "$FUNCTION_NAME" --region us-east-1 \
  --cli-binary-format raw-in-base64-out --payload fileb://examples/builder-loft.json \
  build/response.json
python3 -m json.tool build/response.json
```

AWS requires authenticated access to deploy and invoke. The ZIP targets Linux ARM64 and Python 3.12. [Amazon Nova Lite model and regional availability](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-lite.html)

## Tests

```sh
uv run --locked python -m unittest discover -s tests -v
```
