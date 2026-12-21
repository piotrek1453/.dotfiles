#!/usr/bin/env bash

source "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/common.sh"

require_non_root
require_arch
require_command sudo

ZCCACHE_BIN='/usr/bin/zccache'
[[ -x "$ZCCACHE_BIN" ]] || die "Required command not found: $ZCCACHE_BIN"

WRAPPER_DIR='/usr/local/lib/zccache/wrappers'
ALIAS_DIR='/usr/local/bin'
WRAPPER_TMP="$(mktemp)"
trap 'rm -f "$WRAPPER_TMP"' EXIT

COMPILERS=(
	'cc'
	'c++'
	'gcc'
	'g++'
	'clang'
	'clang++'
	'clang-cl'
	'emcc'
	'em++'
	'rustc'
)

for compiler in "${COMPILERS[@]}"; do
	compiler_path="/usr/bin/$compiler"
	wrapper_path="$WRAPPER_DIR/$compiler"
	alias_path="$ALIAS_DIR/$compiler"

	if [[ ! -x "$compiler_path" ]]; then
		skip "Compiler not found, skipping zccache wrapper: $compiler_path"
		continue
	fi

	if [[ -e "$alias_path" || -L "$alias_path" ]]; then
		if [[ -L "$alias_path" ]] && [[ "$(readlink "$alias_path")" == "$wrapper_path" ]]; then
			:
		elif [[ -L "$alias_path" ]] && [[ "$(readlink -f "$alias_path")" == "$compiler_path" ]]; then
			:
		else
			die "Refusing to overwrite existing compiler command: $alias_path"
		fi
	fi
	if [[ -e "$wrapper_path" || -L "$wrapper_path" ]]; then
		if [[ ! -f "$wrapper_path" ]] || ! grep -Fxq '# Managed by dotfiles zccache-wrappers.sh' "$wrapper_path"; then
			die "Refusing to overwrite existing zccache wrapper: $wrapper_path"
		fi
	fi

	printf '#!/usr/bin/bash\n# Managed by dotfiles zccache-wrappers.sh\nexec %q %q "$@"\n' \
		"$ZCCACHE_BIN" "$compiler_path" >"$WRAPPER_TMP"
	sudo install -Dm755 "$WRAPPER_TMP" "$wrapper_path"
	sudo ln -sfnT "$wrapper_path" "$alias_path"
	info "Installed zccache wrapper: $alias_path"
done
