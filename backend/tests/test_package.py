import layer_server


def test_package_imports():
    assert layer_server.__version__


def test_terracotta_dependency_installed():
    import terracotta

    assert terracotta.__version__
