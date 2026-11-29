# SPDX-FileCopyrightText: 2021 The meson-python developers
#
# SPDX-License-Identifier: MIT

import pathlib
import re

import packaging.version
import pyproject_metadata
import pytest

from mesonpy import Metadata


try:
    import packaging.licenses as packaging_licenses
except ImportError:
    packaging_licenses = None


def test_package_name():
    name = 'package.Test'
    metadata = Metadata(name='package.Test', version=packaging.version.Version('0.0.1'))
    assert metadata.name == name
    assert metadata.canonical_name == 'package-test'


def test_package_name_from_pyproject():
    name = 'package.Test'
    pyproject = {'project': {
        'name': 'package.Test',
        'version': '0.0.1',
    }}
    metadata = Metadata.from_pyproject(pyproject, pathlib.Path())
    assert metadata.name == name
    assert metadata.canonical_name == 'package-test'


def test_package_name_invalid():
    with pytest.raises(pyproject_metadata.ConfigurationError, match='Invalid project name'):
        Metadata(name='.test', version=packaging.version.Version('0.0.1'))


def test_unsupported_dynamic():
    pyproject = {'project': {
        'name': 'unsupported-dynamic',
        'version': '0.0.1',
        'dynamic': ['dependencies'],
    }}
    with pytest.raises(pyproject_metadata.ConfigurationError, match='Unsupported dynamic fields: "dependencies"'):
        Metadata.from_pyproject(pyproject, pathlib.Path())


def test_missing_version():
    pyproject = {'project': {
        'name': 'missing-version',
    }}
    match = '|'.join((
        # pyproject-metatadata 0.8.0 and later
        re.escape('Field "project.version" missing and "version" not specified in "project.dynamic"'),
        # pyproject-metatadata 0.9.0 and later
        re.escape('Field "project.version" missing and \'version\' not specified in "project.dynamic"'),
    ))
    with pytest.raises(pyproject_metadata.ConfigurationError, match=match):
        Metadata.from_pyproject(pyproject, pathlib.Path())


@pytest.mark.skipif(packaging_licenses is None, reason='packaging too old')
def test_normalize_license():
    pyproject = {'project': {
        'name': 'test',
        'version': '1.2.3',
        'license': 'mit or bsd-3-clause',
    }}
    metadata = Metadata.from_pyproject(pyproject, pathlib.Path())
    assert metadata.license == 'MIT OR BSD-3-Clause'


@pytest.mark.skipif(packaging_licenses is None, reason='packaging too old')
def test_invalid_license():
    pyproject = {'project': {
        'name': 'test',
        'version': '1.2.3',
        'license': 'Foo',
    }}
    with pytest.raises(packaging_licenses.InvalidLicenseExpression, match='Unknown license: \'foo\''):
        Metadata.from_pyproject(pyproject, pathlib.Path())


@pytest.mark.parametrize('key', ['import-names', 'import-namespaces'])
def test_import_metadata_requires_supported_parser(monkeypatch, key):
    monkeypatch.setattr('mesonpy._PYPROJECT_METADATA_VERSION', (0, 9))
    data = {'project': {'name': 'test', 'version': '1.0.0', key: []}}
    with pytest.raises(pyproject_metadata.ConfigurationError, match=r'pyproject-metadata >= 0\.10\.0'):
        Metadata.from_pyproject(data)


@pytest.mark.skipif(
    packaging.version.Version(pyproject_metadata.__version__) < packaging.version.Version('0.10.0'),
    reason='pyproject-metadata too old',
)
def test_import_metadata_rfc822():
    data = {'project': {
        'name': 'test',
        'version': '1.0.0',
        'import-names': ['shared.example'],
        'import-namespaces': ['shared'],
    }}
    metadata = Metadata.from_pyproject(data).as_rfc822()
    assert metadata['Metadata-Version'] == '2.5'
    assert metadata.get_all('Import-Name') == ['shared.example']
    assert metadata.get_all('Import-Namespace') == ['shared']
