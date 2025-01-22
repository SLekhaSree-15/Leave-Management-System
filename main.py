from flask import Flask, render_template, request, flash
import pandas as pd
import os
import random

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Change to your own secret key
dataset_path = 'employee_data.csv'   # Default dataset path

# Check if the uploaded CSV file exists
def load_dataset():
    if os.path.exists(dataset_path):
        return pd.read_csv(dataset_path)
    else:
        return pd.DataFrame(columns=["Employee Name", "Employee Number", "State", "Zip", "DOB", "Age", "Sex", "MaritalDesc", "CitizenDesc", "Hispanic/Latino", "RaceDesc", "Reason For Term", "Employment Status", "Department", "Position", "Pay Rate", "Manager Name", "Employee Source", "Performance Score", "Date of Hire", "Date of Termination", "Leaves Taken", "Leave Reasons"])

# Initialize leave data
df = load_dataset()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    global df
    if 'file' not in request.files:
        flash('No file part!', 'error')
        return render_template('index.html')

    file = request.files['file']
    if file.filename == '':
        flash('No selected file!', 'error')
        return render_template('index.html')

    if file and file.filename.endswith('.csv'):
        df = pd.read_csv(file)

        # Initialize additional columns
        if 'Leaves Taken' not in df.columns:
            df['Leaves Taken'] = [3] * len(df)  # Example initialization for existing employees
        if 'Leave Reasons' not in df.columns:
            df['Leave Reasons'] = ["Vacation"] * len(df)  # Default reasons

        df.to_csv(dataset_path, index=False)
        flash('File successfully uploaded!', 'success')
    else:
        flash('Invalid file format. Please upload a CSV file.', 'error')

    return render_template('index.html')

def categorize_reason(leave_reason):
    """Categorize leave reasons into predefined types."""
    vacation_keywords = ["vacation", "holiday", "family vacation"]
    sick_keywords = ["sick", "fever", "cold", "cough", "illness", "medical"]
    urgent_keywords = ["urgent", "emergency", "important"]

    leave_reason_lower = leave_reason.lower()

    if any(keyword in leave_reason_lower for keyword in vacation_keywords):
        return "Vacation"
    elif any(keyword in leave_reason_lower for keyword in sick_keywords):
        return "Sick"
    elif any(keyword in leave_reason_lower for keyword in urgent_keywords):
        return "Urgent"
    else:
        return leave_reason  # Return as is if it doesn't match known categories

@app.route('/apply_leave', methods=['POST'])
def apply_leave():
    global df
    employee_name = request.form['employee_name']
    leave_reason_input = request.form['leave_reason']
    leave_days = int(request.form['leave_days'])

    # Categorize the leave reason
    leave_reason = categorize_reason(leave_reason_input)

    # Check if employee exists
    if employee_name not in df['Employee Name'].values:
        flash(f'Sorry, but we could not find any employee named "{employee_name}". Please double-check the name and try again.', 'error')
        return render_template('index.html')

    employee_data = df[df['Employee Name'] == employee_name].iloc[0]
    leaves_taken = employee_data['Leaves Taken']
    previous_leave_reasons = employee_data['Leave Reasons'].split(", ")  # Split to get reasons as list

    # Determine leave approval or denial
    valid_reasons = ["Vacation", "Sick", "Urgent", "Medical", "Personal"]
    sensitive_reasons = ["Urgent", "Medical", "Sick"]
    denial_messages = [
        f"Leave denied because you previously took leaves for reasons such as {', '.join(previous_leave_reasons)}.",
        f"Unfortunately, your request for '{leave_reason}' cannot be approved due to prior leaves taken.",
        f"We regret to inform you that your leave request cannot be granted as you have already utilized your leave quota for reasons like {', '.join(previous_leave_reasons)}.",
        "Your previous leave history shows that you have taken excessive leave. Unfortunately, we cannot approve this request."
    ]

    if leave_reason in sensitive_reasons:
        leave_status = "Granted"
        approval_reason = f"Leave granted for {leave_reason} due to its sensitive nature."
    elif leave_reason in valid_reasons and leaves_taken + leave_days <= 5:  # Example condition
        leave_status = "Granted"
        approval_reason = f"Leave granted for {leave_reason}."
    else:
        leave_status = "Denied"
        denial_reason = random.choice(denial_messages)  # Randomly choose a denial reason
        if leaves_taken + leave_days > 5:
            denial_reason += " Additionally, you have exceeded your leave limits."
        else:
            denial_reason += f" The reason provided '{leave_reason_input}' is not valid. Please provide a valid reason."

        approval_reason = ""

    # Update dataset
    if leave_status == "Granted":
        df.loc[df['Employee Name'] == employee_name, 'Leaves Taken'] += leave_days
        df.loc[df['Employee Name'] == employee_name, 'Leave Reasons'] += f", {leave_reason_input}"
    df.to_csv(dataset_path, index=False)

    # Render the report
    return render_template('report.html', 
                           employee_name=employee_name, 
                           leave_reason=leave_reason_input, 
                           leave_days=leave_days,
                           leave_status=leave_status,
                           approval_reason=approval_reason,
                           denial_reason=denial_reason if leave_status == "Denied" else "")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

