from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Bid, Contractor, Package, UserProfile


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your email',
    }))
    first_name = forms.CharField(required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your first name',
    }))
    last_name = forms.CharField(required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your last name',
    }))
    role = forms.ChoiceField(
        choices=[('contractor', 'Contractor'), ('council', 'Council Staff')],
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text="Select your role in the system"
    )
    organization = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your company or council name (optional)',
        }),
        help_text="Name of your company or council"
    )
    phone = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your phone number (optional)',
        })
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choose a username',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Enter password',
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm password',
        })


class BidSubmissionForm(forms.ModelForm):
    class Meta:
        model = Bid
        fields = ['contractor', 'bid_amount', 'proposal']
        widgets = {
            'contractor': forms.Select(attrs={
                'class': 'form-control',
            }),
            'bid_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your bid amount in GBP',
                'min': '0',
            }),
            'proposal': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Describe your proposal, experience, and why you should be awarded this contract...',
                'rows': 6,
            }),
        }
        labels = {
            'contractor': 'Select Your Company',
            'bid_amount': 'Bid Amount (£)',
            'proposal': 'Your Proposal',
        }

    def __init__(self, *args, **kwargs):
        self.package = kwargs.pop('package', None)
        super().__init__(*args, **kwargs)

    def clean_bid_amount(self):
        bid_amount = self.cleaned_data.get('bid_amount')
        if bid_amount <= 0:
            raise forms.ValidationError("Bid amount must be greater than zero.")
        return bid_amount

    def clean(self):
        cleaned_data = super().clean()
        contractor = cleaned_data.get('contractor')

        if self.package and contractor:
            # Check if this contractor has already bid on this package
            existing_bid = Bid.objects.filter(
                package=self.package,
                contractor=contractor
            ).exists()

            if existing_bid:
                raise forms.ValidationError(
                    f"{contractor.name} has already submitted a bid for this package."
                )

        return cleaned_data