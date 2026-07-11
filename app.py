import streamlit as st
import pandas as pd
import pickle
import pyodbc
import warnings

warnings.filterwarnings('ignore', category=UserWarning)

# ==========================================
# 1. Database Connection & Insertion Logic
# ==========================================
DB_CONN_STR = (
    r'DRIVER={ODBC Driver 17 for SQL Server};'
    r'SERVER=Omar_ABdelwahab\NEW;'
    r'DATABASE=Prediction;'
    r'Trusted_Connection=yes;'
)

def save_normalized_prediction(student_info, prediction_info, predicted_score):
    try:
        conn = pyodbc.connect(DB_CONN_STR)
        cursor = conn.cursor()
        cursor.execute("SELECT StudentID FROM Students WHERE StudentID = ?", (student_info['id'],))
        row = cursor.fetchone()

        if not row:
            insert_student = """
            INSERT INTO Students (StudentID, StudentName, Gender, SchoolType, FamilyIncome, ParentalEducationLevel, LearningDisabilities)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(insert_student, (
                student_info['id'], student_info['name'], student_info['gender'], 
                student_info['school_type'], student_info['family_income'], 
                student_info['parental_education'], student_info['learning_disabilities']
            ))
        else:
            update_student = """
            UPDATE Students 
            SET StudentName = ?, Gender = ?, SchoolType = ?, FamilyIncome = ?, ParentalEducationLevel = ?, LearningDisabilities = ?
            WHERE StudentID = ?
            """
            cursor.execute(update_student, (
                student_info['name'], student_info['gender'], student_info['school_type'], 
                student_info['family_income'], student_info['parental_education'], 
                student_info['learning_disabilities'], student_info['id']
            ))

        insert_prediction = """
        INSERT INTO PredictionLogs (
            StudentID, HoursStudied, AttendancePercentage, ParentalInvolvement, AccessToResources,
            SleepHours, PreviousScores, MotivationLevel, TutoringSessions, TeacherQuality,
            PeerInfluence, PhysicalActivity, DistanceFromHome, InternetAccess, ExtracurricularActivities, PredictedScore
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(insert_prediction, (
            student_info['id'], prediction_info['hours_studied'], prediction_info['attendance'],
            prediction_info['parental_involvement'], prediction_info['access_to_resources'],
            prediction_info['sleep_hours'], prediction_info['previous_scores'],
            prediction_info['motivation_level'], prediction_info['tutoring_sessions'],
            prediction_info['teacher_quality'], prediction_info['peer_influence'],
            prediction_info['physical_activity'], prediction_info['distance_from_home'],
            prediction_info['internet_access'], prediction_info['extracurricular_activities'],
            predicted_score
        ))

        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        st.error(f"Database Error: {e}")

def execute_read_query(query, params=None):
    try:
        conn = pyodbc.connect(DB_CONN_STR)
        if params:
            df_result = pd.read_sql(query, conn, params=params)
        else:
            df_result = pd.read_sql(query, conn)
        conn.close()
        return df_result
    except Exception as e:
        st.error(f"Error executing query: {e}")
        return None

# ==========================================
# 2. Dictionary of SQL Queries
# ==========================================
QUERIES = {
    "1. Top 10 students with the highest predicted exam scores": """
SELECT TOP 10 
    S.StudentID, 
    S.StudentName, 
    P.PredictedScore,
    P.HoursStudied,
    P.AttendancePercentage
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
ORDER BY P.PredictedScore DESC;
""",
    "2. Top-performing student for each school type": """
WITH RankedStudents AS (
    SELECT 
        S.StudentID,
        S.StudentName,
        S.SchoolType,
        P.PredictedScore,
        ROW_NUMBER() OVER(PARTITION BY S.SchoolType ORDER BY P.PredictedScore DESC) as Rank
    FROM Students S
    JOIN PredictionLogs P ON S.StudentID = P.StudentID
)
SELECT StudentID, StudentName, SchoolType, PredictedScore
FROM RankedStudents
WHERE Rank = 1;
""",
    "3. Attendance Trends impact on Predicted Scores": """
SELECT 
    AttendancePercentage, 
    COUNT(StudentID) AS NumberOfStudents,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY AttendancePercentage
ORDER BY AttendancePercentage ASC;
""",
    "4. Average predicted scores based on sleep hours": """
SELECT 
    SleepHours,
    COUNT(StudentID) AS NumberOfStudents,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY SleepHours
ORDER BY SleepHours ASC;
""",
    "5. Parental Education Level and Economic impacts on student performance": """
SELECT 
    S.FamilyIncome,
    S.ParentalEducationLevel,
    COUNT(S.StudentID) AS TotalStudents,
    AVG(P.PredictedScore) AS AverageScore
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
GROUP BY S.FamilyIncome, S.ParentalEducationLevel
ORDER BY AverageScore DESC;
""",
    "6. Performance of students with and without learning disabilities": """
SELECT 
    CASE WHEN S.LearningDisabilities = 1 THEN 'Yes' ELSE 'No' END AS HasLearningDisability,
    COUNT(S.StudentID) AS NumberOfStudents,
    AVG(P.AttendancePercentage) AS AverageAttendance,
    AVG(P.PredictedScore) AS AverageScore
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
GROUP BY S.LearningDisabilities;
""",
    "7. Average score per weekly tutoring session": """
SELECT 
    TutoringSessions AS SessionsPerWeek,
    COUNT(PredictionID) AS StudentsCount,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY TutoringSessions
ORDER BY TutoringSessions ASC;
""",
    "8. Impact of technology and internet on predicted score": """
SELECT 
    CASE WHEN ExtracurricularActivities = 1 THEN 'Yes' ELSE 'No' END AS 'Does Extracurricular',
    CASE WHEN InternetAccess = 1 THEN 'Yes' ELSE 'No' END AS 'Has Internet',
    COUNT(PredictionID) AS 'Total Students',
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY ExtracurricularActivities, InternetAccess
ORDER BY AveragePredictedScore DESC;
""",
    "9. Impact of distance from home to school on predicted score": """
SELECT 
    DistanceFromHome,
    COUNT(PredictionID) AS NumberOfStudents,
    AVG(AttendancePercentage) AS AverageAttendance,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY DistanceFromHome
ORDER BY 
    CASE DistanceFromHome 
        WHEN 'Near' THEN 1 
        WHEN 'Moderate' THEN 2 
        WHEN 'Far' THEN 3 
    END;
""",
    "10. List of students with low predicted scores and poor attendance (At-Risk)": """
SELECT 
    S.StudentID,
    S.StudentName,
    P.AttendancePercentage,
    P.HoursStudied,
    P.PredictedScore
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
WHERE P.PredictedScore < 60 
  AND P.AttendancePercentage < 75
ORDER BY P.PredictedScore ASC;
"""
,
"11. Get all data for a specific student by ID": """
SELECT 
    S.*, 
    P.PredictionDate, P.HoursStudied, P.AttendancePercentage, P.PredictedScore,
    P.MotivationLevel, P.TutoringSessions, P.Sleephours, P.PreviousScores
FROM Students S
LEFT JOIN PredictionLogs P ON S.StudentID = P.StudentID
WHERE S.StudentID = ?;
"""
}

# ==========================================
# 3. Main Streamlit UI Setup
# ==========================================
st.set_page_config(page_title="Student Exam Score Predictor", layout="wide")
st.title("🎓 Student Exam Score Predictor & Analytics")
st.image("https://images.ctfassets.net/mrbo2ykgx5lt/24042/020297b25ffce8398280cb06da0cecb5/psychology-academic-achievement-good-exam-results.jpg?&w=912&fm=webp&q=80", width=700)

# Load the models safely
model = None
scaler = None
try:
    with open("scaler.pkl", "rb") as f_scaler:
        scaler = pickle.load(f_scaler)
    with open("model.pkl", "rb") as f_model:
        model = pickle.load(f_model)
except FileNotFoundError:
    st.error("⚠️ Error: 'model.pkl' or 'scaler.pkl' not found in the current folder. Please ensure they are uploaded.")

tab1, tab2 = st.tabs(["🎯 Predict & Save", "📊 Database Insights & Analytics"])

# ------------------------------------------
# TAB 1: Prediction Form
# ------------------------------------------
with tab1:
    st.write("This tab predicts a student's exam score based on various factors and logs it to SQL Server.")

    st.subheader("📋 Student Identification")
    student_id = st.text_input("Enter Student Code / ID")
    student_name = st.text_input("Enter Student Name")
    st.markdown("---")

    # --- User Inputs ---
    col1, col2, col3 = st.columns(3)

    with col1:
        hours_studied = st.slider('Hours Studied per Day', min_value=0, max_value=44, value=2)
        attendance = st.slider('Attendance Percentage', min_value=0, max_value=100, value=75)
        parental_involvement = st.selectbox('Parental Involvement', options=['Low', 'Medium', 'High'])
        access_to_resources = st.selectbox('Access to Learning Resources', options=['Low', 'Medium', 'High'])
        sleep_hours = st.slider('Average Sleep Hours', min_value=4, max_value=10, value=6)

    with col2:
        previous_scores = st.slider('Previous Exam Scores (%)', min_value=0, max_value=100, value=60)
        motivation_level = st.selectbox('Motivation Level', options=['Low', 'Medium', 'High'])
        tutoring_sessions = st.slider('Tutoring Sessions per Week', min_value=0, max_value=8, value=1)
        family_income = st.selectbox('Family Income Level', options=['Low', 'Medium', 'High'])
        teacher_quality = st.selectbox('Teacher Quality', options=['Low', 'Medium', 'High'])

    with col3:
        peer_influence = st.selectbox('Peer Influence', options=['Negative', 'Neutral', 'Positive'])
        physical_activity = st.slider('Physical Activity (Hours per Week)', min_value=0, max_value=6, value=2)
        parental_education_level = st.selectbox('Parental Education Level', options=['High School', 'College', 'Postgraduate'])
        distance_from_home_label = st.selectbox('Distance from Home to School', options=['Near', 'Moderate', 'Far'])
        gender = st.selectbox('Gender', options=['Female', 'Male'])

    school_type = st.selectbox('School Type', options=['Private', 'Public'])
    internet_access = st.selectbox('Internet Access', options=['No', 'Yes'])
    extracurricular_activities = st.selectbox('Participates in Extracurricular Activities', options=['No', 'Yes'])
    learning_disabilities = st.selectbox('Has Learning Disabilities', options=['No', 'Yes'])

    # --- Manual Encoding ---
    gender_Male = 1 if gender == 'Male' else 0
    school_type_Public = 1 if school_type == 'Public' else 0
    internet_access_Yes = 1 if internet_access == 'Yes' else 0
    extracurricular_activities_Yes = 1 if extracurricular_activities == 'Yes' else 0
    learning_disabilities_Yes = 1 if learning_disabilities == 'Yes' else 0

    ordinal_maps = {
        'parental_involvement': {'Low': 0, 'Medium': 1, 'High': 2},
        'access_to_resources': {'Low': 0, 'Medium': 1, 'High': 2},
        'motivation_level': {'Low': 0, 'Medium': 1, 'High': 2},
        'family_income': {'Low': 0, 'Medium': 1, 'High': 2},
        'teacher_quality': {'Low': 0, 'Medium': 1, 'High': 2},
        'peer_influence': {'Negative': 0, 'Neutral': 1, 'Positive': 2},
        'parental_education_level': {'High School': 0, 'College': 1, 'Postgraduate': 2},
        'distance_from_home': {'Near': 0, 'Moderate': 1, 'Far': 2}
    }

    if st.button("Predict Exam Score", type="primary"):
        if not student_id or not student_name:
            st.warning("⚠️ Please enter both Student ID and Student Name before predicting.")
        elif model is None or scaler is None:
            st.error("⚠️ Cannot predict because model.pkl or scaler.pkl is missing.")
        else:
            input_data = [[
                hours_studied, attendance, ordinal_maps['parental_involvement'][parental_involvement],
                ordinal_maps['access_to_resources'][access_to_resources], sleep_hours, previous_scores,
                ordinal_maps['motivation_level'][motivation_level], tutoring_sessions, ordinal_maps['family_income'][family_income],
                ordinal_maps['teacher_quality'][teacher_quality], ordinal_maps['peer_influence'][peer_influence], physical_activity,
                ordinal_maps['parental_education_level'][parental_education_level], ordinal_maps['distance_from_home'][distance_from_home_label],
                gender_Male, school_type_Public, internet_access_Yes, extracurricular_activities_Yes, learning_disabilities_Yes
            ]]

            columns = [
                'hours_studied', 'attendance', 'parental_involvement', 'access_to_resources', 'sleep_hours', 'previous_scores',
                'motivation_level', 'tutoring_sessions', 'family_income', 'teacher_quality', 'peer_influence', 'physical_activity',
                'parental_education_level', 'distance_from_home', 'gender_Male', 'school_type_Public', 'internet_access_Yes',
                'extracurricular_activities_Yes', 'learning_disabilities_Yes'
            ]

            input_df = pd.DataFrame(input_data, columns=columns)
            scaled_cols = ['attendance', 'previous_scores', 'hours_studied', 'tutoring_sessions']
            input_df[scaled_cols] = scaler.transform(input_df[scaled_cols])

            predicted_score = model.predict(input_df)[0]
            st.write(f"**Predicted Exam Score for {student_name}:**")
            st.success(f"{predicted_score:.0f}%")

            student_info = {
                'id': student_id, 'name': student_name, 'gender': "Male" if gender_Male else "Female",
                'school_type': "Public" if school_type_Public else "Private", 'family_income': family_income,
                'parental_education': parental_education_level, 'learning_disabilities': learning_disabilities_Yes
            }

            prediction_info = {
                'hours_studied': hours_studied, 'attendance': attendance, 'parental_involvement': parental_involvement,
                'access_to_resources': access_to_resources, 'sleep_hours': sleep_hours, 'previous_scores': previous_scores,
                'motivation_level': motivation_level, 'tutoring_sessions': tutoring_sessions, 'teacher_quality': teacher_quality,
                'peer_influence': peer_influence, 'physical_activity': physical_activity, 'distance_from_home': distance_from_home_label,
                'internet_access': internet_access_Yes, 'extracurricular_activities': extracurricular_activities_Yes
            }

            save_normalized_prediction(student_info, prediction_info, float(predicted_score))
            st.info("✅ Prediction successfully saved to the SQL Server database.")

# ------------------------------------------
# TAB 2: Data Analytics & Queries
# ------------------------------------------
with tab2:
    st.subheader("💡 SQL Server Insights")
    st.write("pyodbc and SQL Server bridge the SQL environment directly into Python, enabling seamless data management.")

    selected_query_title = st.selectbox(
        "Select a SQL Query to run against the database:", 
        list(QUERIES.keys())
    )
    search_id = None
    if "specific student" in selected_query_title:
        search_id = st.text_input("🔍 Enter Student ID to search:")

    if st.button("Run SQL Query", type="secondary"):
        query_text = QUERIES[selected_query_title]   
        if "specific student" in selected_query_title and not search_id:
            st.warning("⚠️ Please enter a Student ID first.")
        else:
            st.markdown("**SQL Query Executed:**")
            display_query = query_text.replace("?", f"'{search_id}'") if search_id else query_text
            st.code(display_query, language='sql')

            with st.spinner("Fetching data from SQL Server..."):
                if search_id:
                    result_df = execute_read_query(query_text, params=(search_id,))
                else:
                    result_df = execute_read_query(query_text)

            if result_df is not None and not result_df.empty:
                st.dataframe(result_df, use_container_width=True)
            elif result_df is not None and result_df.empty:
                st.warning("No data found for this query (or invalid Student ID).")
