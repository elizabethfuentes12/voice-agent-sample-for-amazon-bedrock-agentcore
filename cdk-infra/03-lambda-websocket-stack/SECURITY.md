# Security Configuration

## Overview

This stack implements **production-grade security** for Lambda Function URLs with Nova Sonic streaming:

✅ **Cognito User Pool** - Email + password authentication with strong password policy  
✅ **Cognito Identity Pool** - AWS credentials for authenticated users only  
✅ **IAM Authentication** - Lambda Function URL requires AWS Signature V4  
✅ **CORS Restrictions** - No wildcards allowed, must specify frontend domains  
✅ **Least Privilege** - Cognito users can only invoke Lambda, nothing else

---

## Authentication Flow

```
1. User signs up/logs in → Cognito User Pool
2. Frontend gets JWT tokens (id_token, access_token)
3. Frontend exchanges JWT → Cognito Identity Pool
4. Identity Pool returns temporary AWS credentials (AccessKeyId, SecretKey, SessionToken)
5. Frontend signs Lambda requests with AWS Signature V4
6. Lambda validates IAM signature before processing
```

---

## Deployment Configuration

### Required Environment Variable

```bash
# Production
export ALLOWED_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"

# Local development
export ALLOWED_ORIGINS="http://localhost:3000"
```

### Deploy Command

```bash
cd cdk-infra/03-lambda-websocket-stack
source .venv/bin/activate
cdk deploy --require-approval never
```

---

## Frontend Integration

### 1. Install AWS SDK

```bash
npm install @aws-sdk/client-cognito-identity @aws-sdk/credential-providers aws4fetch
```

### 2. Authentication Example (React/TypeScript)

```typescript
import { CognitoIdentityClient } from "@aws-sdk/client-cognito-identity";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";
import { AwsClient } from "aws4fetch";

// Get credentials from Cognito Identity Pool
const credentials = fromCognitoIdentityPool({
  client: new CognitoIdentityClient({ region: "us-east-1" }),
  identityPoolId: "us-east-1:YOUR-IDENTITY-POOL-ID",
  logins: {
    "cognito-idp.us-east-1.amazonaws.com/YOUR-USER-POOL-ID": idToken, // From Cognito login
  },
});

// Sign request with AWS Signature V4
const aws = new AwsClient({
  accessKeyId: (await credentials()).accessKeyId,
  secretAccessKey: (await credentials()).secretAccessKey,
  sessionToken: (await credentials()).sessionToken,
  region: "us-east-1",
});

// Call Lambda Function URL with streaming
const response = await aws.fetch("LAMBDA_FUNCTION_URL", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ actor_id: userId, session_id: sessionId }),
});

// Process streaming response
const reader = response.body.getReader();
while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  // Handle audio chunks...
}
```

---

## Password Policy

```python
min_length=8
require_lowercase=True
require_uppercase=True
require_digits=True
require_symbols=True
```

**Example valid passwords:**
- `MyP@ssw0rd!`
- `Practice2024#`
- `Speak!ng123`

---

## CORS Configuration

### ❌ What NOT to do

```python
allowed_origins=["*"]  # NEVER in production - anyone can call your API
```

### ✅ Correct Production Config

```python
allowed_origins=[
    "https://yourdomain.com",
    "https://www.yourdomain.com",
    "https://d1234567890.cloudfront.net",  # CloudFront domain
]
```

### ✅ Local Development

```python
allowed_origins=["http://localhost:3000"]
```

---

## Security Checklist

Before going to production, verify:

- [ ] `ALLOWED_ORIGINS` set to specific domains (no `*`)
- [ ] Lambda Function URL has `auth_type=AWS_IAM` (not `NONE`)
- [ ] Cognito User Pool configured with email verification
- [ ] Password policy enforced (8+ chars, uppercase, lowercase, digits, symbols)
- [ ] Identity Pool has `allow_unauthenticated_identities=False`
- [ ] Frontend signs all requests with AWS Signature V4
- [ ] SSM parameters secured (only frontend needs to read them)

---

## Cost Implications

| Component | Cost |
|-----------|------|
| Cognito User Pool | First 50,000 MAUs free, then $0.00550 per MAU |
| Cognito Identity Pool | Free |
| Lambda Function URL | Free (no additional charge) |
| Lambda Invocations | $0.20 per 1M requests |
| Lambda Duration | $0.0000166667 per GB-second |

**Estimate for 1,000 users (10 sessions/month each):**
- Cognito: Free (< 50K MAUs)
- Lambda: ~$5-10/month

---

## Troubleshooting

### Error: "Missing Authentication Token"

**Cause:** Request not signed with AWS Signature V4

**Solution:** Use `aws4fetch` or AWS SDK to sign requests

### Error: "User is not authorized"

**Cause:** Cognito user's temporary credentials expired or invalid

**Solution:** Re-authenticate with Cognito and get fresh credentials

### Error: "Origin not allowed"

**Cause:** Frontend domain not in `allowed_origins` list

**Solution:** Redeploy stack with correct `ALLOWED_ORIGINS` env var

---

## References

- [Lambda Function URLs with IAM Auth](https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html)
- [Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
- [AWS Signature V4](https://docs.aws.amazon.com/general/latest/gr/signature-version-4.html)
- [CORS Best Practices](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)
