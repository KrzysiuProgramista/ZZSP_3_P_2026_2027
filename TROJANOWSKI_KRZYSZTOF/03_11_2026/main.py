import pandas as pd

# Load the CSV file
df = pd.read_csv('Titanic-Dataset.csv')

# 1. Survival rate per passenger class
survival_rate_per_class = df.groupby('Pclass')['Survived'].mean()
print("Survival rate per passenger class:")
print(survival_rate_per_class)

# 2. Survival rate per sex
survival_rate_per_sex = df.groupby('Sex')['Survived'].mean()
print("\nSurvival rate per sex:")
print(survival_rate_per_sex)

# 3. Survival rate per class AND sex
survival_rate_per_class_and_sex = df.groupby(['Pclass', 'Sex'])['Survived'].mean()
print("\nSurvival rate per class and sex:")
print(survival_rate_per_class_and_sex)

# 4. Average age per class
average_age_per_class = df.groupby('Pclass')['Age'].mean()
print("\nAverage age per class:")
print(average_age_per_class)

# 5. Average fare per embarkation port
average_fare_per_embarkation = df.groupby('Embarked')['Fare'].mean()
print("\nAverage fare per embarkation port:")
print(average_fare_per_embarkation)

# 6. Number of passengers per class who were travelling alone (SibSp == 0 and Parch == 0)
number_of_passengers_alone = df[(df['SibSp'] == 0) & (df['Parch'] == 0)].groupby('Pclass')['Pclass'].count()
print("\nNumber of passengers per class who were travelling alone:")
print(number_of_passengers_alone)

# 7. Class with the highest proportion of children
proportion_of_children = df[df['Age'] < 18].groupby('Pclass')['Pclass'].count() / df.groupby('Pclass')['Pclass'].count()
highest_proportion_of_children_class = proportion_of_children.idxmax()
print("\nClass with the highest proportion of children:")
print(highest_proportion_of_children_class)
