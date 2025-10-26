"""Shim to allow Django to use PyMySQL as MySQLdb on platforms where
building mysqlclient is difficult (e.g., Windows).

This module intentionally only catches ImportError so that other errors
during import or initialization are not silently swallowed.
"""
try:
	import pymysql  # type: ignore
	pymysql.install_as_MySQLdb()
except ImportError:
	# PyMySQL not installed in the environment. Let Django raise an
	# appropriate error later when it attempts to connect to the DB.
	pass

