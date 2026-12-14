import studio


def test_package_imports():
    assert studio.__version__


def test_terracotta_dependency_installed():
    import terracotta

    assert terracotta.__version__
