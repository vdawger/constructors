#!/usr/bin/env bash
set -euo pipefail
export GH_PAGER=cat

REPO=${REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}
RULESET_NAME="Protect main"

gh api -X PATCH "repos/$REPO" --silent --input - <<'EOF'
{
  "allow_squash_merge": true,
  "allow_merge_commit": false,
  "allow_rebase_merge": true,
  "delete_branch_on_merge": true,
  "allow_update_branch": true,
  "has_wiki": false,
  "security_and_analysis": {
    "secret_scanning": {"status": "enabled"},
    "secret_scanning_push_protection": {"status": "enabled"}
  }
}
EOF

gh api -X PUT "repos/$REPO/vulnerability-alerts" --silent
gh api -X PUT "repos/$REPO/automated-security-fixes" --silent
gh api -X PUT "repos/$REPO/private-vulnerability-reporting" --silent

gh api -X PUT "repos/$REPO/actions/permissions/workflow" --silent \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
gh api -X PUT "repos/$REPO/actions/permissions/fork-pr-contributor-approval" --silent \
  -f approval_policy=all_external_contributors

RULESET=$(cat <<EOF
{
  "name": "$RULESET_NAME",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "bypass_actors": [{"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "always"}],
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {
      "required_approving_review_count": 1,
      "require_code_owner_review": true,
      "dismiss_stale_reviews_on_push": true,
      "require_last_push_approval": true,
      "required_review_thread_resolution": true
    }}
  ]
}
EOF
)

ID=$(gh api "repos/$REPO/rulesets" -q ".[] | select(.name == \"$RULESET_NAME\") | .id")
if [ -n "$ID" ]; then
  echo "$RULESET" | gh api -X PUT "repos/$REPO/rulesets/$ID" --silent --input -
else
  echo "$RULESET" | gh api -X POST "repos/$REPO/rulesets" --silent --input -
fi

echo "Ruleset:"
gh api "repos/$REPO/rulesets" -q '.[] | "  \(.name): \(.enforcement)"'
echo "People with write access or more (should be only you):"
gh api "repos/$REPO/collaborators" -q '.[] | select(.permissions.push) | "  \(.login) (\(.role_name))"'
echo "Deploy keys (should be none unless you added one):"
gh api "repos/$REPO/keys" -q '.[] | "  \(.title) read_only=\(.read_only)"'
