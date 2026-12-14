from setuptools import find_packages, setup


package_name = "simuone_speech"


setup(
    name=package_name,
    version="0.1.0",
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
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="vivek",
    maintainer_email="vivek@todo.todo",
    description="Simu-One Piper speech manager",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            (
                "speech_node = "
                "simuone_speech.speech_node:main"
            ),
        ],
    },
)
