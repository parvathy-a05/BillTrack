
from django import forms
from .models import Profile


class ProfileForm(forms.ModelForm):

    class Meta:
        model = Profile
        fields = ['image']

    def clean_image(self):
        image = self.cleaned_data.get('image')

        if image:
            if image.size > 2 * 1024 * 1024:
                raise forms.ValidationError(
                    "Image size should not exceed 2 MB."
                )

            allowed_extensions = ['jpg', 'jpeg', 'png']
            extension = image.name.rsplit('.', 1)[-1].lower()

            if extension not in allowed_extensions:
                raise forms.ValidationError(
                    "Only JPG, JPEG and PNG images are allowed."
                )

        return image
