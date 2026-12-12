"""Expose precompiled .pyc files from a rules_python py_library target."""

load("@rules_python//python:defs.bzl", "PyInfo")

def _pyc_files_impl(ctx):
    pycs = []
    for dep in ctx.attr.deps:
        info = dep[PyInfo]
        pycs.append(info.transitive_pyc_files)
        pycs.append(info.transitive_implicit_pyc_files)
    return [DefaultInfo(files = depset(transitive = pycs))]

pyc_files = rule(
    implementation = _pyc_files_impl,
    attrs = {
        "deps": attr.label_list(providers = [PyInfo]),
    },
)
