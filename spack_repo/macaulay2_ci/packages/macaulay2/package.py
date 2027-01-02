# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.packages.macaulay2.package import Macaulay2 as BuiltinMacaulay2

from spack.package import *


def _emacs_submodule(package):
    # The other submodules are all libraries that spack provides.
    return ["M2/Macaulay2/editors/emacs"]


class Macaulay2(BuiltinMacaulay2):
    """
    CI-only overlay of the builtin macaulay2 package, adding Macaulay2's
    development branch.
    Everything else is inherited from builtin; nothing is duplicated here
    except the develop branch's configure arguments.
    This whole repo goes away once the develop version is upstreamed.
    """

    git = "https://github.com/Macaulay2/M2.git"

    version("develop", branch="development", submodules=_emacs_submodule)

    variant("doc", default=True, when="@develop",
            description="build the documentation (adds hours to the build)")

    # A git checkout has no generated M2/configure.
    depends_on("autoconf", type="build", when="@develop")
    depends_on("automake", type="build", when="@develop")
    depends_on("libtool", type="build", when="@develop")

    # Replaces builtin's unconditional dependency, which is deleted below.
    depends_on("fortran", type="build", when="@:1.26.11")

    @when("@develop")
    def autoreconf(self, spec, prefix):
        with working_dir(join_path(self.stage.source_path, "M2")):
            Executable("./autogen.sh")()

    def configure_args(self):
        if not self.spec.satisfies("@develop"):
            return super().configure_args()
        # super() can't be used here: it needs spack_f77, which is undefined
        # without a Fortran dependency.  --enable-documentation=download is
        # left out because the documentation tarball for a version doesn't
        # exist until after its release.
        args = [
            "--with-system-libs",
            "--with-fplll",
            f"--with-boost-libdir={self.spec['boost'].prefix.lib}",
            f"CPPFLAGS=-I{self.spec['cddlib'].prefix.include}/cddlib",
        ]
        if self.spec.satisfies("~doc"):
            args.append("--enable-documentation=no")
        return args


# No directive removes an inherited dependency.  This is safe because a
# subclass gets its own copy of the dependencies dict.
del Macaulay2.dependencies[Spec()]["fortran"]
