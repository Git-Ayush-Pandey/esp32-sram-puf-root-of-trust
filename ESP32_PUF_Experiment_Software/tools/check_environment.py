import importlib

mods = ["serial", "numpy"]
for name in mods:
    try:
        m = importlib.import_module(name)
        print(f"{name}: OK ({getattr(m, '__version__', 'unknown version')})")
    except ImportError:
        print(f"{name}: MISSING")
