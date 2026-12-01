import pytest
from app.services.semantic import cosine_similarity
def test_cosine_validation():
 assert cosine_similarity([1,0],[1,0])==pytest.approx(1)
 assert cosine_similarity([1,0],[0,1])==pytest.approx(0)
 assert cosine_similarity([1,0],[-1,0])==pytest.approx(-1)
 with pytest.raises(ValueError): cosine_similarity([0,0],[1,0])
 with pytest.raises(ValueError): cosine_similarity([1],[1,2])
