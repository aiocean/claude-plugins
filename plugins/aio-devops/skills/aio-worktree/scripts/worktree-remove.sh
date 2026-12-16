#!/bin/bash
# Remove a wtr- worktree and its branch.
# Usage: worktree-remove.sh <worktree_path_or_name> [--force]
# Example: worktree-remove.sh ../myrepo--wtr-feature
#          worktree-remove.sh feature            (resolves to the registered *--wtr-feature worktree)
#          worktree-remove.sh feature --force    (discard uncommitted changes, delete unmerged branch)
#
# Safety: only registered, non-main worktrees whose folder matches *--wtr-* are removed.
# Removal goes through `git worktree remove`; the script never deletes a directory by itself.

set -euo pipefail

TARGET=""
FORCE=0
for arg in "$@"; do
    case "$arg" in
        --force) FORCE=1 ;;
        *) TARGET="$arg" ;;
    esac
done

if [ -z "$TARGET" ]; then
    echo "Usage: worktree-remove.sh <worktree_path_or_name> [--force]"
    exit 1
fi

git rev-parse --git-dir > /dev/null

# Physical absolute path of an existing directory (resolves symlinks such as /tmp -> /private/tmp).
abs_dir() {
    (cd "$1" 2>/dev/null && pwd -P)
}

# Registered worktrees: parallel arrays of path and branch, first entry is the main worktree.
WT_PATHS=()
WT_BRANCHES=()
current_path=""
current_branch=""
while IFS= read -r line; do
    case "$line" in
        "worktree "*) current_path="${line#worktree }"; current_branch="" ;;
        "branch refs/heads/"*) current_branch="${line#branch refs/heads/}" ;;
        "")
            if [ -n "$current_path" ]; then
                WT_PATHS+=("$(abs_dir "$current_path" || echo "$current_path")")
                WT_BRANCHES+=("$current_branch")
            fi
            current_path=""
            ;;
    esac
done < <(git worktree list --porcelain; echo)

MAIN_WORKTREE="${WT_PATHS[0]}"

# Resolve TARGET to the index of a registered worktree.
MATCH=-1
if [ -d "$TARGET" ]; then
    TARGET_PATH=$(abs_dir "$TARGET")
    for i in "${!WT_PATHS[@]}"; do
        [ "${WT_PATHS[$i]}" = "$TARGET_PATH" ] && MATCH=$i
    done
    if [ "$MATCH" -lt 0 ]; then
        echo "Error: '$TARGET' ($TARGET_PATH) is not a registered git worktree. Nothing removed."
        echo "Registered worktrees:"
        git worktree list
        exit 1
    fi
else
    COUNT=0
    for i in "${!WT_PATHS[@]}"; do
        case "$(basename "${WT_PATHS[$i]}")" in
            *"--wtr-${TARGET}") MATCH=$i; COUNT=$((COUNT + 1)) ;;
        esac
    done
    if [ "$COUNT" -eq 0 ]; then
        echo "Error: no registered worktree folder ends with '--wtr-${TARGET}'."
        echo "Registered worktrees:"
        git worktree list
        exit 1
    fi
    if [ "$COUNT" -gt 1 ]; then
        echo "Error: '$TARGET' matches $COUNT worktrees. Pass the path instead."
        git worktree list
        exit 1
    fi
fi

WORKTREE_PATH="${WT_PATHS[$MATCH]}"
BRANCH_NAME="${WT_BRANCHES[$MATCH]}"

if [ "$MATCH" -eq 0 ] || [ "$WORKTREE_PATH" = "$MAIN_WORKTREE" ]; then
    echo "Error: '$WORKTREE_PATH' is the main worktree. Refusing to remove it."
    exit 1
fi

case "$(basename "$WORKTREE_PATH")" in
    *--wtr-*) ;;
    *)
        echo "Error: '$WORKTREE_PATH' was not created by worktree-create.sh (folder must match *--wtr-*)."
        echo "Remove it yourself with: git worktree remove '$WORKTREE_PATH'"
        exit 1
        ;;
esac

case "$(pwd -P)/" in
    "$WORKTREE_PATH"/*)
        echo "Error: the current directory is inside the worktree being removed."
        echo "cd to the main worktree first: cd '$MAIN_WORKTREE'"
        exit 1
        ;;
esac

if [ "$FORCE" -eq 0 ] && [ -n "$(git -C "$WORKTREE_PATH" status --porcelain)" ]; then
    echo "Error: Worktree has uncommitted changes!"
    echo ""
    git -C "$WORKTREE_PATH" status --short
    echo ""
    echo "Options:"
    echo "  1. Commit or stash changes first"
    echo "  2. Use --force to discard them: worktree-remove.sh $TARGET --force"
    exit 1
fi

echo "Removing worktree: $WORKTREE_PATH"
[ -n "$BRANCH_NAME" ] && echo "Branch: $BRANCH_NAME"
echo ""

if [ "$FORCE" -eq 1 ]; then
    git -C "$MAIN_WORKTREE" worktree remove --force "$WORKTREE_PATH"
else
    git -C "$MAIN_WORKTREE" worktree remove "$WORKTREE_PATH"
fi
git -C "$MAIN_WORKTREE" worktree prune

# Delete the branch only when it follows the wtr- convention.
case "$BRANCH_NAME" in
    wtr-*)
        echo "Deleting branch '$BRANCH_NAME'..."
        if [ "$FORCE" -eq 1 ]; then
            git -C "$MAIN_WORKTREE" branch -D "$BRANCH_NAME"
        elif ! git -C "$MAIN_WORKTREE" branch -d "$BRANCH_NAME"; then
            echo "Warning: branch '$BRANCH_NAME' kept because it has unmerged commits."
            echo "Sync it first, or delete it with: git branch -D $BRANCH_NAME"
        fi
        ;;
    "") echo "Worktree had a detached HEAD; no branch to delete." ;;
    *) echo "Branch '$BRANCH_NAME' kept (not a wtr- branch)." ;;
esac

echo ""
echo "Worktree removed successfully!"
