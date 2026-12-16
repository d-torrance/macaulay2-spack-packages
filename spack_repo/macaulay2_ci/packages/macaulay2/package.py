# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.packages.macaulay2.package import Macaulay2 as BuiltinMacaulay2

from spack.package import *


def _emacs_submodule(package):
    # --with-system-libs makes the library submodules (bdwgc, flint, givaro,
    # googletest, ...) unnecessary.  autogen.sh only needs M2.el, and cloning
    # the rest would add several hundred megabytes to every CI run.
    return ["M2/Macaulay2/editors/emacs"]


class Macaulay2(BuiltinMacaulay2):
    """
    CI-only overlay of the builtin macaulay2 package, adding Macaulay2's
    development branch and vendoring the pending upstream fixes noted below.
    Everything else is inherited from builtin; nothing is duplicated here
    except the develop branch's configure arguments.
    This whole repo goes away once the develop version is upstreamed.
    """

    git = "https://github.com/Macaulay2/M2.git"

    # M2's development branch.  Note the repository's *default* branch is
    # "stable", not "development", and there is no "master".
    version("develop", branch="development", submodules=_emacs_submodule)

    variant("doc", default=True, when="@develop",
            description="build the documentation (adds hours to the build)")

    # Both the release and the development branch want gfan 0.8, which the
    # overlay in ../gfan supplies until spack-packages#6090 merges.  This
    # constraint is what selects it: 0.8beta is a prerelease, so a bare `gfan`
    # concretizes to builtin's 0.6.2 instead, and 0.6.2 doesn't build on macOS
    # at all.  ("@1.26.06:" covers develop too -- spack sorts branch versions
    # above numeric ones.)  It also keeps the two tiers in step: the deps job
    # adds this repo unconditionally, so if a build job didn't, the two would
    # concretize gfan differently and miss the build cache.
    depends_on("gfan@0.8beta:", type=("build", "run"), when="@1.26.06:")

    # A git checkout has no generated M2/configure.
    depends_on("autoconf", type="build", when="@develop")
    depends_on("automake", type="build", when="@develop")
    depends_on("libtool", type="build", when="@develop")

    # The development branch no longer needs a Fortran compiler (M2#4873), so
    # narrow builtin's unconditional dependency, withdrawn below, to releases.
    depends_on("fortran", type="build", when="@:1.26.11")

    @when("@develop")
    def autoreconf(self, spec, prefix):
        with working_dir(join_path(self.stage.source_path, "M2")):
            Executable("./autogen.sh")()

    def configure_args(self):
        if not self.spec.satisfies("@develop"):
            return super().configure_args()
        # builtin's arguments, less two.  F77=$spack_f77: without the Fortran
        # dependency spack_f77 is undefined, so builtin's configure_args raises
        # a NameError and can't be called at all.  And
        # --enable-documentation=download, which fetches
        # Macaulay2-docs-$(PACKAGE_VERSION).tar.gz.  That tarball is only
        # built after the corresponding release, so it is missing for a
        # development snapshot whenever M2/VERSION is ahead of the last
        # release.  Drop the option and let M2 build the documentation
        # itself, as it does by default.
        args = [
            "--with-system-libs",
            "--with-fplll",
            f"--with-boost-libdir={self.spec['boost'].prefix.lib}",
            f"CPPFLAGS=-I{self.spec['cddlib'].prefix.include}/cddlib",
        ]
        if self.spec.satisfies("~doc"):
            args.append("--enable-documentation=no")
        return args


# Drop builtin's allow-older-gfan.patch, which only lets M2 accept gfan older
# than the 0.8beta required above.  Its condition, "@1.26.06:", takes in
# develop as well (spack sorts branch versions above numeric ones), and there
# it would fail outright: it edits M2/configure, which a git checkout doesn't
# have.  There is no directive for withdrawing an inherited patch, but a
# subclass gets its own copy of the patches dict.  Builtin drops the patch
# once spack-packages#6090 merges, and this then fails loudly with a KeyError:
# delete it along with the gfan overlay.
del Macaulay2.patches[Spec("@1.26.06:")]

# Likewise withdraw builtin's unconditional Fortran dependency, narrowed above.
del Macaulay2.dependencies[Spec()]["fortran"]
