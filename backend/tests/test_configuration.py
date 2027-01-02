from aiops.commun.configuration import Configuration


def test_adresse_construite_depuis_les_variables_postgres():
    configuration = Configuration(
        aiops_database_url=None, postgres_user="u", postgres_password="p", postgres_host="h", postgres_port=1
    )
    assert configuration.url_base == "postgresql+psycopg://u:p@h:1/aiops"


def test_adresse_complete_prioritaire():
    configuration = Configuration(aiops_database_url="postgresql+psycopg://x@y/z")
    assert configuration.url_base == "postgresql+psycopg://x@y/z"
