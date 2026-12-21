"""Project package initialization.

Uses PyMySQL as a drop-in replacement for MySQLdb so Django connects
cleanly to MySQL Workbench / MySQL Server 8.0 on Windows without
requiring C++ build tools.
"""
try:
    import pymysql

    pymysql.version_info = (2, 2, 1, "final", 0)
    pymysql.install_as_MySQLdb()
except ImportError:
    pass
