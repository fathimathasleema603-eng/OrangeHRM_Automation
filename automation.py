
import os
import logging
import pandas as pd

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException


# Folder paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
LOG_DIR = os.path.join(BASE_DIR, "logs")
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")

for folder in [OUTPUT_DIR, LOG_DIR, SCREENSHOT_DIR]:
    os.makedirs(folder, exist_ok=True)

CSV_PATH = os.path.join(OUTPUT_DIR, "employee_data.csv")

BASE_URL = "https://opensource-demo.orangehrmlive.com"
EMPLOYEE_LIST_URL = BASE_URL + "/web/index.php/pim/viewEmployeeList"

logging.basicConfig(
    filename=os.path.join(LOG_DIR, "automation.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    force=True
)


def normalize(value):
    return " ".join(str(value or "").casefold().split())


def run_automation(username, password, first_name, middle_name, last_name):

    driver = None
    current_step = "Starting automation"
    generated_employee_id = ""

    result = {
        "status": "Failed",
        "message": "",
        "employee": {
            "First Name": first_name,
            "Middle Name": middle_name,
            "Last Name": last_name,
            "Employee ID": "Not generated yet"
        },
        "employees": []
    }

    try:
        logging.info("Automation started")

        # 1. Login
        current_step = "Logging into OrangeHRM"

        driver = webdriver.Chrome()
        driver.maximize_window()
        wait = WebDriverWait(driver, 30)

        driver.get(BASE_URL)

        wait.until(EC.visibility_of_element_located(
            (By.NAME, "username")
        )).send_keys(username)

        wait.until(EC.visibility_of_element_located(
            (By.NAME, "password")
        )).send_keys(password)

        wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "button[type='submit']")
        )).click()

        wait.until(EC.visibility_of_element_located(
            (By.XPATH, "//h6[normalize-space()='Dashboard']")
        ))

        logging.info("Login successful")

        # 2. Open Add Employee
        current_step = "Opening Add Employee page"

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//span[normalize-space()='PIM']")
        )).click()

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//*[self::a or self::button][normalize-space()='Add Employee']")
        )).click()

        wait.until(EC.visibility_of_element_located(
            (By.NAME, "firstName")
        ))

        driver.save_screenshot(
            os.path.join(SCREENSHOT_DIR, "add_employee_page.png")
        )

        # 3. Enter employee details
        current_step = "Entering employee details"

        wait.until(EC.visibility_of_element_located(
            (By.NAME, "firstName")
        )).send_keys(first_name)

        middle_field = wait.until(EC.visibility_of_element_located(
            (By.NAME, "middleName")
        ))

        if middle_name:
            middle_field.send_keys(middle_name)

        wait.until(EC.visibility_of_element_located(
            (By.NAME, "lastName")
        )).send_keys(last_name)

        # 4. Read generated Employee ID
        current_step = "Reading Employee ID"

        employee_id_field = wait.until(EC.visibility_of_element_located(
            (By.XPATH, "//label[normalize-space()='Employee Id']/../following-sibling::div//input")
        ))

        wait.until(lambda d: bool(
            (employee_id_field.get_attribute("value") or "").strip()
        ))

        generated_employee_id = (
            employee_id_field.get_attribute("value") or ""
        ).strip()

        if not generated_employee_id:
            raise Exception("Employee ID was not generated")

        result["employee"]["Employee ID"] = generated_employee_id

        # 5. Save employee
        current_step = "Saving employee record"

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[@type='submit']")
        )).click()

        # 6. Verify employee creation
        current_step = "Verifying employee creation"

        wait.until(EC.visibility_of_element_located(
            (By.XPATH, "//h6[normalize-space()='Personal Details']")
        ))

        saved_id_field = wait.until(EC.visibility_of_element_located(
            (By.XPATH, "//label[normalize-space()='Employee Id']/../following-sibling::div//input")
        ))

        wait.until(lambda d:
            (saved_id_field.get_attribute("value") or "").strip()
            == generated_employee_id
        )

        driver.save_screenshot(
            os.path.join(SCREENSHOT_DIR, "employee_created.png")
        )

        # 7. Open Employee List
        current_step = "Opening Employee List"

        driver.get(EMPLOYEE_LIST_URL)

        wait.until(EC.visibility_of_element_located(
            (By.XPATH, "//*[self::h5 or self::h6][contains(normalize-space(),'Employee Information')]")
        ))

        # 8. Search employee by ID
        current_step = "Searching Employee List"

        search_field = wait.until(EC.visibility_of_element_located(
            (By.XPATH, "//label[contains(normalize-space(),'Employee Id')]/following::input[1]")
        ))

        search_field.clear()
        search_field.send_keys(generated_employee_id)

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[@type='submit']")
        )).click()

        # 9. Extract employee data
        current_step = "Extracting employee data"

        def find_employee_data(driver):
            try:
                rows = driver.find_elements(By.XPATH, "//div[@role='row']")

                for row in rows:
                    cells = row.find_elements(
                        By.XPATH, "./div[@role='cell']"
                    )
                    values = [cell.text.strip() for cell in cells]

                    if len(values) >= 6 and values[1] == generated_employee_id:
                        return {
                            "Employee ID": values[1],
                            "First (& Middle) Name": values[2],
                            "Last Name": values[3],
                            "Job Title": values[4],
                            "Employment Status": values[5]
                        }

                return False

            except StaleElementReferenceException:
                logging.info("Table refreshed. Retrying.")
                return False

        matched_employee = wait.until(find_employee_data)

        extracted_data = [{
            "Employee ID": matched_employee["Employee ID"],
            "First Name": first_name,
            "Middle Name": middle_name,
            "First (& Middle) Name": matched_employee["First (& Middle) Name"],
            "Last Name": matched_employee["Last Name"],
            "Job Title": matched_employee["Job Title"],
            "Employment Status": matched_employee["Employment Status"]
        }]

        # 10. Verify employee details
        current_step = "Verifying employee details"

        expected_first_middle = " ".join(
            part for part in [first_name, middle_name] if part
        )

        found_employee = extracted_data[0]

        if normalize(found_employee["Employee ID"]) != normalize(generated_employee_id):
            raise Exception("Employee ID verification failed")

        if normalize(found_employee["First (& Middle) Name"]) != normalize(expected_first_middle):
            raise Exception("First and middle name verification failed")

        if normalize(found_employee["Last Name"]) != normalize(last_name):
            raise Exception("Last name verification failed")

        driver.save_screenshot(
            os.path.join(SCREENSHOT_DIR, "employee_list.png")
        )

        # 11. Append data to CSV
        current_step = "Exporting employee data to CSV"

        dataframe = pd.DataFrame(extracted_data)

        dataframe.to_csv(
            CSV_PATH,
            mode="a",
            header=not os.path.exists(CSV_PATH) or os.path.getsize(CSV_PATH) == 0,
            index=False
        )

        logging.info("CSV saved: %s", CSV_PATH)

        # 12. Update dashboard
        result["status"] = "Success"
        result["message"] = (
            f"Employee created and verified successfully. "
            f"Employee ID: {generated_employee_id}. "
            "Employee data exported to CSV."
        )
        result["employees"] = extracted_data

        logging.info("Automation completed successfully")

    except Exception as e:

        logging.exception("Automation failed during: %s", current_step)

        if driver:
            try:
                driver.save_screenshot(
                    os.path.join(SCREENSHOT_DIR, "automation_error.png")
                )
            except Exception:
                logging.exception("Screenshot capture failed")

        result["status"] = "Failed"
        result["message"] = (
            f"Failed during: {current_step}. "
            f"Error: {type(e).__name__}: {str(e)}"
        )

    finally:

        if driver:
            try:
                if "/auth/login" not in driver.current_url:

                    logout_wait = WebDriverWait(driver, 10)

                    logout_wait.until(EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, ".oxd-userdropdown-tab")
                    )).click()

                    logout_wait.until(EC.element_to_be_clickable(
                        (By.XPATH, "//a[normalize-space()='Logout']")
                    )).click()

                    logout_wait.until(EC.visibility_of_element_located(
                        (By.NAME, "username")
                    ))

                    logging.info("Logout successful")

            except Exception:
                logging.exception("Logout failed")

            finally:
                driver.quit()
                logging.info("Chrome closed")

    return result
