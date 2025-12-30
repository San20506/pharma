"""
Pharma AI - Image Classifier
PyTorch-based pharmaceutical image classification for counterfeit detection.
"""
import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image
import io
from typing import Tuple, Dict


class PharmaceuticalClassifier:
    """
    CNN-based classifier for pharmaceutical image classification.
    Uses pretrained ResNet50 with custom classifier head.
    """
    
    CLASSES = ["authentic", "counterfeit", "damaged", "unknown"]
    
    def __init__(self, model_path: str = None, device: str = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = self._build_model()
        
        if model_path:
            self.load_weights(model_path)
        
        self.model.to(self.device)
        self.model.eval()
        
        # Image preprocessing
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
        ])
    
    def _build_model(self) -> nn.Module:
        """Build ResNet50 model with custom classifier."""
        model = models.resnet50(pretrained=True)
        
        # Freeze early layers
        for param in list(model.parameters())[:-20]:
            param.requires_grad = False
        
        # Replace classifier head
        num_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(num_features, 512),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(512, len(self.CLASSES)),
        )
        
        return model
    
    def load_weights(self, model_path: str):
        """Load model weights from file."""
        state_dict = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(state_dict)
    
    def preprocess(self, image_data: bytes) -> torch.Tensor:
        """Preprocess image bytes for inference."""
        image = Image.open(io.BytesIO(image_data)).convert("RGB")
        tensor = self.transform(image)
        return tensor.unsqueeze(0)  # Add batch dimension
    
    @torch.no_grad()
    def predict(self, image_data: bytes) -> Tuple[str, float, Dict[str, float]]:
        """
        Predict classification for image.
        
        Args:
            image_data: Raw image bytes
        
        Returns:
            Tuple of (predicted_class, confidence, all_probabilities)
        """
        # Preprocess
        tensor = self.preprocess(image_data).to(self.device)
        
        # Forward pass
        outputs = self.model(tensor)
        probabilities = torch.softmax(outputs, dim=1)[0]
        
        # Get prediction
        confidence, predicted_idx = torch.max(probabilities, 0)
        predicted_class = self.CLASSES[predicted_idx.item()]
        
        # All probabilities
        all_probs = {
            cls: prob.item() 
            for cls, prob in zip(self.CLASSES, probabilities)
        }
        
        return predicted_class, confidence.item(), all_probs
    
    @torch.no_grad()
    def predict_batch(self, images: list) -> list:
        """Predict classifications for batch of images."""
        results = []
        for image_data in images:
            pred_class, confidence, probs = self.predict(image_data)
            results.append({
                "classification": pred_class,
                "confidence": confidence,
                "probabilities": probs,
            })
        return results


# Singleton model instance
_classifier: PharmaceuticalClassifier = None


def get_classifier(model_path: str = None) -> PharmaceuticalClassifier:
    """Get classifier singleton."""
    global _classifier
    if _classifier is None:
        _classifier = PharmaceuticalClassifier(model_path)
    return _classifier
