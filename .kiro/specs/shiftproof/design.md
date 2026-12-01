# ShiftProof design

The Strands agent interprets the cancellation message. It can submit confirmed absences to the deterministic coverage tool or ask the caller a clarification question. The application returns the tool result directly. The caller reviews the original message excerpts before acting on the proposal.

A minimum-cost maximum-flow solver matches stations to available volunteers with the required skills. Every station and volunteer has capacity one. Eligible assignments carry a cost of zero when they preserve the original assignment and one otherwise. If stations remain uncovered, the solver follows alternate assignments to identify a group with fewer eligible volunteers than stations.

The CLI can use Ollama or Amazon Bedrock. On AWS, IAM controls invocation of the Lambda function, which uses Amazon Nova Lite for inference. The CloudFormation template provisions the function and execution role. An S3 object supplies the deployment ZIP.
