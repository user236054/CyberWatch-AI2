"""
Enums partagés — isolés dans leur propre module pour ne pas forcer
une dépendance à SQLAlchemy/la base de données sur les modules purement
logiques (scoring, dédup, IA) qui n'ont besoin que des valeurs.
"""
import enum


class Severity(str, enum.Enum):
    CRITICAL = "critique"
    HIGH = "eleve"
    MEDIUM = "moyen"
    LOW = "faible"
