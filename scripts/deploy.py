
import argparse
import os
from pathlib import Path

import tableauserverclient as TSC


def main():
    parser = argparse.ArgumentParser(description="Publish a Tableau workbook")
    parser.add_argument("--workbook", required=True)
    args = parser.parse_args()

    # Environment configuration
    server_url = os.environ["TABLEAU_SERVER"]
    site = os.environ["TABLEAU_SITE"]
    project_name = os.environ["TABLEAU_PROJECT"]
    workbook_name = os.environ["TABLEAU_WORKBOOK"]

    # Authentication
    token_name = os.environ["TABLEAU_TOKEN_NAME"]
    token_secret = os.environ["TABLEAU_TOKEN_SECRET"]

    # Validate workbook
    workbook_path = Path(args.workbook)

    if not workbook_path.is_file() or workbook_path.suffix.lower() not in {".twb", ".twbx"}:
        raise ValueError("Workbook must be an existing .twb or .twbx file")

    # Connect to Tableau
    server = TSC.Server(server_url, use_server_version=True)
    auth = TSC.PersonalAccessTokenAuth(token_name, token_secret, site)

    with server.auth.sign_in(auth):

        # Find target project
        projects = list(TSC.Pager(server.projects))
        matches = [p for p in projects if p.name == project_name]

        if len(matches) != 1:
            raise RuntimeError(
                "Expected exactly one matching Tableau project; "
                "check project name and permissions"
            )

        project = matches[0]

        # Find existing workbook
        workbooks = list(TSC.Pager(server.workbooks))
        existing = [
            w for w in workbooks
            if w.name == workbook_name and w.project_id == project.id
        ]

        if len(existing) > 1:
            raise RuntimeError("Multiple workbooks match target name and project")

        # Determine publishing mode
        item = TSC.WorkbookItem(project.id, name=workbook_name)

        mode = (
            TSC.Server.PublishMode.Overwrite
            if existing
            else TSC.Server.PublishMode.CreateNew
        )

        # Publish workbook
        published = server.workbooks.publish(
            item,
            str(workbook_path.resolve()),
            mode
        )

        print(
            f"Published workbook '{published.name}' "
            f"to project '{project.name}' (ID: {published.id})"
        )


if __name__ == "__main__":
    main()
