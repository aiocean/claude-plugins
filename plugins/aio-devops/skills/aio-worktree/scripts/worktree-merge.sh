#!/bin/bash
# Merge worktree branch to its parent branch
# Usage: worktree-merge.sh [direction]
#   direction: "to-parent" (default) or "from-parent"
#
# Must be run from within a worktree directory

set -e

DIRECTION="${1:-to-parent}"

# Verify we're in a git worktree
if ! git rev-parse --git-dir &> /dev/null; then
    echo "Error: Not in a git repository"
    exit 1
fi

CURRENT_BRANCH=$(git branch --show-current)
REPO_ROOT=$(git rev-parse --show-toplevel)

# Parent branch: main, then master, then origin's default branch (same rule as worktree-sync.sh)
find_parent_branch() {
    local current="$1"
    local main_branch

    if git show-ref --verify --quiet refs/heads/main; then
        main_branch="main"
    elif git show-ref --verify --quiet refs/heads/master; then
        main_branch="master"
    else
        main_branch=$(git remote show origin 2>/dev/null | grep 'HEAD branch' | cut -d: -f2 | xargs)
    fi

    # The parent branch has no parent
    if [ "$current" = "$main_branch" ]; then
        echo ""
        return
    fi

    echo "$main_branch"
}

# Check if working directory is clean
check_clean() {
    local path="$1"
    if [ -n "$(git -C "$path" status --porcelain)" ]; then
        echo "Error: Working directory has uncommitted changes at $path"
        echo "Commit or stash changes before merging."
        exit 1
    fi
}

PARENT_BRANCH=$(find_parent_branch "$CURRENT_BRANCH")

if [ -z "$PARENT_BRANCH" ]; then
    echo "Error: Cannot find parent branch for '$CURRENT_BRANCH'"
    exit 1
fi

echo "Current branch: $CURRENT_BRANCH"
echo "Parent branch: $PARENT_BRANCH"
echo "Direction: $DIRECTION"
echo ""

if [ "$DIRECTION" = "to-parent" ]; then
    # Merge current branch into parent
    # Need to find parent's worktree or use main repo

    PARENT_WORKTREE=$(git worktree list --porcelain | grep -B2 "branch refs/heads/$PARENT_BRANCH" | grep "worktree" | cut -d' ' -f2 || echo "")

    if [ -z "$PARENT_WORKTREE" ]; then
        echo "Error: Parent branch '$PARENT_BRANCH' has no worktree."
        echo "Create a worktree for it first, or merge manually."
        exit 1
    fi

    check_clean "$PARENT_WORKTREE"

    echo "Merging '$CURRENT_BRANCH' into '$PARENT_BRANCH'..."
    cd "$PARENT_WORKTREE"

    if git merge --no-edit "$CURRENT_BRANCH"; then
        echo ""
        echo "Merge successful!"
        echo "Parent worktree updated at: $PARENT_WORKTREE"
    else
        echo ""
        git merge --abort
        echo "Merge aborted due to conflicts; nothing was merged."
        echo "Run worktree-sync.sh (rebase) instead, or merge manually in: $PARENT_WORKTREE"
        exit 1
    fi

elif [ "$DIRECTION" = "from-parent" ]; then
    # Merge parent into current branch
    check_clean "$REPO_ROOT"

    echo "Merging '$PARENT_BRANCH' into '$CURRENT_BRANCH'..."

    if git merge --no-edit "$PARENT_BRANCH"; then
        echo ""
        echo "Merge successful!"
    else
        echo ""
        git merge --abort
        echo "Merge aborted due to conflicts; nothing was merged."
        echo "Merge manually: git merge $PARENT_BRANCH (in $REPO_ROOT), resolve, then commit."
        exit 1
    fi
else
    echo "Error: Invalid direction '$DIRECTION'. Use 'to-parent' or 'from-parent'"
    exit 1
fi
