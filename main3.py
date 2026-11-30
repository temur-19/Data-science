import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split


data = pd.read_csv('data/student_final_grade_100.csv')
print(data.columns)
x = data.drop(columns=['attendance_percent', 'midterm_score', 'assignment_avg', 'quiz_avg', 'study_hours_per_week', 'final_grade'])
y = data['final_grade']


X_train, X_test, Y_train, Y_test = train_test_split(x, y, test_size=0.2, random_state=42)
model = LinearRegression()
model.fit(X_train, Y_train)

result = model.predict(X_test)
print(result)