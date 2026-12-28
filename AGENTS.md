# AGENTS.md

Sample of an English practice tutor on Amazon Nova Sonic (speech-to-speech) with AgentCore Memory, a Bedrock Knowledge Base and a Next.js app, deployed as three CDK stacks. The code lives in `voice-agent-with-nova-sonic/`; its `README.md` is the deployment guide.

Stack: Python 3.12+ for stacks 01 and 02 (`aws-cdk-lib` pinned per stack: 2.253.1 and 2.279.0). Node 20+ for stack 03 (`aws-cdk-lib` ^2.254.0, TypeScript ~5.6.3, Next.js 15.5.10, React 19).

## Commands

Run from `voice-agent-with-nova-sonic/cdk-infra/`. Install a stack's `requirements.txt` in its own venv first.

```bash
# Offline synth, no AWS calls (stacks 01 and 02)
cd 01-kb-stack && CDK_OUTDIR=/tmp/cdk-out-01 python3 app.py
cd 02-agentcore-stack && CDK_OUTDIR=/tmp/cdk-out-02 python3 app.py

# Node format checks (stack 03)
cd 03-serverless-nova-sonic-app/cdk && npm install && npm run format:check
cd 03-serverless-nova-sonic-app/app && npm install && npm run format:check && npm run lint

# Live, calls AgentCore Memory, needs AWS credentials
cd 03-serverless-nova-sonic-app/app && npx tsx test-memory-integration.ts
```

Deploy in order 01, 02, 03. These need AWS credentials and create billable resources:

```bash
cd 01-kb-stack && cdk deploy --require-approval never
cd ../02-agentcore-stack && cdk deploy
cd ../03-serverless-nova-sonic-app/cdk && npm install && npx cdk deploy --require-approval never
```

## Gotchas

- `03-serverless-nova-sonic-app/cdk/bin/cdk.ts` imports `../lib/cdk-stack`, but `lib/` is not tracked: the root `.gitignore` pattern `lib/` excludes it. Stack 03 CDK commands and its jest test (`npm test`) cannot run from a clean clone.
- No lockfiles are tracked, so `npm ci` (as the READMEs say) fails. Use `npm install`.
- Stacks 01 and 02 pin different `aws-cdk-lib` versions; change one stack at a time and re-run its offline synth.
- Stacks 01 and 02 export values for later stacks through SSM Parameter Store, which is why the deploy order matters.

## Conventions

- `app.py` in stacks 01 and 02 reads `STAGE` (default `dev`) and `CDK_DEFAULT_REGION` (default `us-east-1`). Account comes from `CDK_DEFAULT_ACCOUNT`; never hard-code it.

## Boundaries

- Always: run the offline synth for each Python stack you change, and `format:check` for each Node project you change.
- Ask first: `cdk deploy` or `cdk destroy`; adding or changing a dependency version; restoring or adding `cdk/lib/`; editing `.gitignore`.
- Never: commit account IDs, ARNs, bucket names or credentials; put a real account ID in a fixture or command (omit the variable, as above).
