#!/usr/bin/env python3
"""target — which repository a ward judges. One answer, for every ward in this folder.

  --repo DIR  >  $YMIR_GUARD_ROOT  >  the repository the ward is RUN IN  >  the ward's own tree

Until 2026-12-11 most wards took the tree from their own file's location, so a ward run against
another repository judged Ymir and reported Ymir's lines as that repository's.

A shell ward evals the answer (it sets ROOT and takes --repo out of its arguments):
  _t="$(python3 -I "$(dirname "${BASH_SOURCE[0]}")/target.py" "$ROOT" "$@")" || exit 2; eval "$_t"
A python ward imports resolve(). The ward's own libraries still load from the ward's tree.
An install verb (--install) always means the ward's own tree: it seats Ymir's hooks in Ymir.
"""
import os, shlex, subprocess, sys

GIT_ENV = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR')


def _toplevel(cwd):
    env = os.environ if cwd == '.' else {k: v for k, v in os.environ.items() if k not in GIT_ENV}
    try:
        p = subprocess.run(['git', '-C', cwd, 'rev-parse', '--show-toplevel'], capture_output=True, text=True, env=env)
    except OSError:
        return ''
    return p.stdout.strip() if p.returncode == 0 else ''


def resolve(own, args):
    """(root, the arguments without --repo, whether --repo points away from the repository we stand in)."""
    rest, repo, it = [], None, iter(args)
    for a in it:
        if a == '--repo':
            repo = next(it, '')
            if not repo:
                raise ValueError('--repo needs a directory')
        elif a.startswith('--repo='):
            repo = a[len('--repo='):]
        else:
            rest.append(a)
    if rest[:1] == ['install'] or '--install' in rest:
        return own, rest, False
    if repo is not None:
        if not os.path.isdir(repo):
            raise ValueError(f'--repo {repo}: not a directory')
        root = _toplevel(os.path.abspath(repo)) or os.path.abspath(repo)
        here = _toplevel('.')
        return root, rest, bool(here) and os.path.realpath(here) != os.path.realpath(root)
    root = os.environ.get('YMIR_GUARD_ROOT') or _toplevel('.')
    if not root:
        print(f'note: not inside a repository — judging the ward\'s own tree, {own}', file=sys.stderr)
    return root or own, rest, False


def main(argv):
    if argv[:1] in (['-h'], ['--help']):
        print('target.py <own-root> [--repo DIR] [args...] — prints the shell that sets ROOT to the repository a ward judges (--repo > $YMIR_GUARD_ROOT > the repository it is run in > own-root)')
        return 0
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        root, rest, away = resolve(argv[0], argv[1:])
    except ValueError as e:
        print(f'error: {e}', file=sys.stderr)
        return 2
    # standing in one repository (a hook) and judging another: the hook's GIT_* must not follow
    unset = f'unset {" ".join(GIT_ENV)}; ' if away else ''
    print(f'{unset}ROOT={shlex.quote(root)}; set -- {" ".join(map(shlex.quote, rest))}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
