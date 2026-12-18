from django import forms
from django.core.exceptions import ValidationError

from .models import DormRoom, RepairOrder, Student


class RepairRequestForm(forms.ModelForm):
    """前台在线报修表单：提交后由系统自动分配对应楼栋宿管员。"""

    class Meta:
        model = RepairOrder
        fields = ['room', 'reporter', 'fault_type', 'description']
        widgets = {
            'description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': '请描述故障位置和现象，例如：插座无电、灯具闪烁等',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['room'].queryset = (
            DormRoom.objects.select_related('building')
            .order_by('building__building_name', 'room_no')
        )
        self.fields['reporter'].queryset = (
            Student.objects.filter(is_living=True)
            .select_related('room')
            .order_by('room__room_no', 'student_no')
        )

    def clean(self):
        cleaned = super().clean()
        room = cleaned.get('room')
        reporter = cleaned.get('reporter')
        if room and reporter and reporter.room_id != room.pk:
            raise ValidationError('报修学生必须属于所选宿舍，请重新确认。')
        return cleaned
