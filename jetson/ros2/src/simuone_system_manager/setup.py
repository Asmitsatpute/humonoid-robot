import os
from glob import glob

from setuptools import find_packages, setup


package_name = "simuone_system_manager"


setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        (
            "share/ament_index/resource_index/packages",
            ["resource/" + package_name],
        ),
        (
            "share/" + package_name,
            ["package.xml"],
        ),
        (
            os.path.join(
                "share",
                package_name,
                "launch",
            ),
            glob("launch/*.launch.py"),
        ),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="vivek",
    maintainer_email="vivek@todo.todo",
    description="Central system manager for Simu-One",
    license="TODO",
    extras_require={
        "test": [
            "pytest",
        ],
    },
    entry_points={
        "console_scripts": [
            (
                "system_manager = "
                "simuone_system_manager."
                "system_manager_node:main"
            ),
        ],
    },
)
