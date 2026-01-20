import subprocess
import sys
from datetime import datetime

def run_step(script_name):
    print(f"\n Running {script_name}")
    result = subprocess.run(
        [sys.executable, script_name],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(" ERROR")
        print(result.stderr)
        raise Exception(f"{script_name} failed")
    else:
        print(" SUCCESS")
        print(result.stdout)


if __name__ == "__main__":
    start_time = datetime.now()
    print(f" ETL STARTED AT {start_time}")

    try:
        run_step("etl/01_extract_transform.py")
        run_step("etl/02_load_to_sql_server.py")

        end_time = datetime.now()
        print(f"\n ETL COMPLETED SUCCESSFULLY")
        print(f" Duration: {end_time - start_time}")

    except Exception as e:
        print("\n ETL FAILED")
        print(str(e))
