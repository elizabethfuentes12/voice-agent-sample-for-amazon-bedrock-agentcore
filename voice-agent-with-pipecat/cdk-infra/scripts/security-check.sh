#!/bin/bash
# Security validation script for Practice Speaking stacks

set -e

echo "🔒 Practice Speaking - Security Validation"
echo "=========================================="
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

FAIL_COUNT=0

# Check 1: ALLOWED_ORIGINS environment variable
echo "1️⃣  Checking ALLOWED_ORIGINS configuration..."
if [ -z "$ALLOWED_ORIGINS" ]; then
    echo -e "${RED}❌ FAIL: ALLOWED_ORIGINS not set${NC}"
    echo "   Set with: export ALLOWED_ORIGINS='https://yourdomain.com'"
    FAIL_COUNT=$((FAIL_COUNT + 1))
elif [[ "$ALLOWED_ORIGINS" == *"*"* ]]; then
    echo -e "${RED}❌ FAIL: ALLOWED_ORIGINS contains wildcard (*)${NC}"
    echo "   Current value: $ALLOWED_ORIGINS"
    echo "   Use specific domains instead"
    FAIL_COUNT=$((FAIL_COUNT + 1))
elif [[ "$ALLOWED_ORIGINS" == *"localhost"* ]]; then
    echo -e "${YELLOW}⚠️  WARNING: ALLOWED_ORIGINS set to localhost${NC}"
    echo "   Current value: $ALLOWED_ORIGINS"
    echo "   This is OK for development, but use production domain before deploying to prod"
else
    echo -e "${GREEN}✅ PASS: ALLOWED_ORIGINS properly configured${NC}"
    echo "   Value: $ALLOWED_ORIGINS"
fi
echo ""

# Check 2: Scan code for security anti-patterns
echo "2️⃣  Scanning code for security issues..."

# Check for FunctionUrlAuthType.NONE in non-comment lines
if grep -r "FunctionUrlAuthType.NONE" cdk-infra/stacks/*.py 2>/dev/null | grep -v "^[[:space:]]*#"; then
    echo -e "${RED}❌ FAIL: Found FunctionUrlAuthType.NONE in code${NC}"
    echo "   Use FunctionUrlAuthType.AWS_IAM instead"
    FAIL_COUNT=$((FAIL_COUNT + 1))
else
    echo -e "${GREEN}✅ PASS: No unauthenticated Lambda Function URLs${NC}"
fi

# Check for wildcard CORS in allowed_origins assignments
if grep -r 'allowed_origins.*=.*\["\*"\]' cdk-infra/stacks/*.py 2>/dev/null | grep -v "^[[:space:]]*#"; then
    echo -e "${RED}❌ FAIL: Found wildcard CORS in code${NC}"
    echo "   Remove default allowed_origins=['*']"
    FAIL_COUNT=$((FAIL_COUNT + 1))
else
    echo -e "${GREEN}✅ PASS: No wildcard CORS in code${NC}"
fi

# Check for hardcoded credentials
if grep -rE "(aws_access_key_id|aws_secret_access_key|password.*=.*['\"])" cdk-infra/ --include="*.py" --include="*.ts" 2>/dev/null | grep -v "^[[:space:]]*#"; then
    echo -e "${RED}❌ FAIL: Potential hardcoded credentials found${NC}"
    FAIL_COUNT=$((FAIL_COUNT + 1))
else
    echo -e "${GREEN}✅ PASS: No hardcoded credentials detected${NC}"
fi

echo ""

# Check 3: Verify deployed Lambda configuration
echo "3️⃣  Checking deployed Lambda Function URL auth..."
FUNCTION_NAME="PracticeSpeaking-S2sStreaming"

if aws lambda get-function --function-name "$FUNCTION_NAME" &>/dev/null; then
    AUTH_TYPE=$(aws lambda get-function-url-config \
        --function-name "$FUNCTION_NAME" \
        --query 'AuthType' \
        --output text 2>/dev/null || echo "NOT_FOUND")

    if [ "$AUTH_TYPE" == "AWS_IAM" ]; then
        echo -e "${GREEN}✅ PASS: Lambda Function URL uses IAM authentication${NC}"
    elif [ "$AUTH_TYPE" == "NONE" ]; then
        echo -e "${RED}❌ FAIL: Lambda Function URL has no authentication!${NC}"
        echo "   Redeploy with auth_type=AWS_IAM"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    else
        echo -e "${YELLOW}⚠️  SKIP: Lambda not deployed or Function URL not configured${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  SKIP: Lambda function not deployed yet${NC}"
fi

echo ""
echo "=========================================="
if [ $FAIL_COUNT -eq 0 ]; then
    echo -e "${GREEN}✅ All security checks passed!${NC}"
    exit 0
else
    echo -e "${RED}❌ $FAIL_COUNT security issue(s) found${NC}"
    echo ""
    echo "Fix the issues above before deploying to production."
    exit 1
fi
