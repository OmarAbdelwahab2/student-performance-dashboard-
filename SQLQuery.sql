create database Prediction
use Prediction


CREATE TABLE Students (
    StudentID NVARCHAR(50) PRIMARY KEY, 
    StudentName NVARCHAR(150) NOT NULL,
    Gender NVARCHAR(10),
    SchoolType NVARCHAR(50),
    FamilyIncome NVARCHAR(50),
    ParentalEducationLevel NVARCHAR(50),
    LearningDisabilities BIT
);


CREATE TABLE PredictionLogs (
    PredictionID INT IDENTITY(1,1) PRIMARY KEY,
    StudentID NVARCHAR(50) FOREIGN KEY REFERENCES Students(StudentID) ON DELETE CASCADE,
    PredictionDate DATETIME DEFAULT GETDATE(),
    HoursStudied INT,
    AttendancePercentage INT,
    ParentalInvolvement NVARCHAR(50),
    AccessToResources NVARCHAR(50),
    SleepHours INT,
    PreviousScores INT,
    MotivationLevel NVARCHAR(50),
    TutoringSessions INT,
    TeacherQuality NVARCHAR(50),
    PeerInfluence NVARCHAR(50),
    PhysicalActivity INT,
    DistanceFromHome NVARCHAR(50),
    InternetAccess BIT,
    ExtracurricularActivities BIT,
    PredictedScore FLOAT
);


SELECT TOP 10 
    S.StudentID, 
    S.StudentName, 
    P.PredictedScore,
    P.HoursStudied,
    P.AttendancePercentage
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
ORDER BY P.PredictedScore DESC;


----------------------------------------------------

----------------------------------------------------

-- ========================================================================
-- 1. top 10 students with the highest predicted exam scores
-- ========================================================================
SELECT TOP 10 
    S.StudentID, 
    S.StudentName, 
    P.PredictedScore,
    P.HoursStudied,
    P.AttendancePercentage
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
ORDER BY P.PredictedScore DESC;


-- ========================================================================
-- 2. top-performing student for each school type 
-- ========================================================================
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


-- ========================================================================
-- 3. Attendance Trends impact on Predicted Scores
-- ========================================================================
SELECT 
    AttendancePercentage, 
    COUNT(StudentID) AS NumberOfStudents,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY AttendancePercentage
ORDER BY AttendancePercentage ASC;


-- ========================================================================
-- 4. average predicted scores based on sleep hours
-- ========================================================================
SELECT 
    SleepHours,
    COUNT(StudentID) AS NumberOfStudents,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY SleepHours
ORDER BY SleepHours ASC;


-- ========================================================================
-- 5. Parental Education Level and Economic impacts on student performance
-- ========================================================================
SELECT 
    S.FamilyIncome,
    S.ParentalEducationLevel,
    COUNT(S.StudentID) AS TotalStudents,
    AVG(P.PredictedScore) AS AverageScore
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
GROUP BY S.FamilyIncome, S.ParentalEducationLevel
ORDER BY AverageScore DESC;


-- ========================================================================
-- 6. performance of students with and without learning disabilities
-- ========================================================================
SELECT 
    CASE WHEN S.LearningDisabilities = 1 THEN 'Yes' ELSE 'No' END AS HasLearningDisability,
    COUNT(S.StudentID) AS NumberOfStudents,
    AVG(P.AttendancePercentage) AS AverageAttendance,
    AVG(P.PredictedScore) AS AverageScore
FROM Students S
JOIN PredictionLogs P ON S.StudentID = P.StudentID
GROUP BY S.LearningDisabilities;


-- ========================================================================
-- 7. Finds the average score per weekly tutoring session 
-- ========================================================================
SELECT 
    TutoringSessions AS SessionsPerWeek,
    COUNT(PredictionID) AS StudentsCount,
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY TutoringSessions
ORDER BY TutoringSessions ASC;


-- ========================================================================
-- 8. Impact of technology and interenet on predicted score
-- ========================================================================
SELECT 
    CASE WHEN ExtracurricularActivities = 1 THEN 'Yes' ELSE 'No' END AS 'Does Extracurricular',
    CASE WHEN InternetAccess = 1 THEN 'Yes' ELSE 'No' END AS 'Has Internet',
    COUNT(PredictionID) AS 'Total Students',
    AVG(PredictedScore) AS AveragePredictedScore
FROM PredictionLogs
GROUP BY ExtracurricularActivities, InternetAccess
ORDER BY AveragePredictedScore DESC;


-- ========================================================================
-- 9. Impact of distance from home to school on predicted score
-- ========================================================================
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


-- ========================================================================
-- 10. list of students who have both low predicted scores and poor attendance 
-- ========================================================================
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