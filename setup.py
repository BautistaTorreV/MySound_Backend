from setuptools import setup, find_packages

setup(
    name="mysound",
    version="0.1",
    packages=find_packages(exclude=["tests", "tests.*"]),
    # Si deseas, añade más metadatos
)