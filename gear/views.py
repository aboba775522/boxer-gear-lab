import pandas as pd
from django.shortcuts import render
from .forms import QuizForm
from .models import EquipmentItem, UserQuizResult


def get_recommended_oz(weight: int) -> str:
    if weight < 60:
        return "8-10"
    if weight < 75:
        return "10-12"
    if weight <= 90:
        return "12-14"
    return "14-16"


def quiz_view(request):
    recommendations = None
    recommended_oz = None

    if request.method == 'POST':
        form = QuizForm(request.POST)
        if form.is_valid():
            weight = form.cleaned_data['weight']
            budget = form.cleaned_data['budget']
            experience = form.cleaned_data['experience']
            recommended_oz = get_recommended_oz(weight)

            items_qs = EquipmentItem.objects.all().values(
                'id',
                'name',
                'brand',
                'price',
                'oz_range',
                'category__name',
                'affiliate_link',
                'image_url',
                'description',
            )

            if items_qs.exists():
                df = pd.DataFrame(list(items_qs))
                df['price_num'] = pd.to_numeric(df['price'], errors='coerce')
                df_filtered = df[df['price_num'] <= budget].copy()

                if not df_filtered.empty:
                    def score_item(row):
                        score = 0
                        oz_text = str(row.get('oz_range') or '')
                        if recommended_oz in oz_text:
                            score += 10

                        desc_text = f"{row.get('name', '')} {row.get('description', '')}".lower()
                        if experience == 'beginner' and ('тренировоч' in desc_text or 'защит' in desc_text):
                            score += 3
                        elif experience == 'intermediate' and ('тренировоч' in desc_text or 'спарринг' in desc_text):
                            score += 3
                        elif experience == 'pro' and ('соревноват' in desc_text or 'проф' in desc_text or 'натуральн' in desc_text):
                            score += 3
                        return score

                    df_filtered['match_score'] = df_filtered.apply(score_item, axis=1)

                    if experience == 'beginner':
                        df_filtered = df_filtered.sort_values(
                            by=['match_score', 'price_num'], ascending=[False, True]
                        )
                    else:
                        df_filtered = df_filtered.sort_values(
                            by=['match_score', 'price_num'], ascending=[False, False]
                        )

                    def clean_oz(val):
                        if pd.isna(val) or str(val).strip() == '':
                            return None
                        return str(val).strip()

                    df_filtered['oz_range'] = df_filtered['oz_range'].apply(clean_oz)

                    recommendations = df_filtered.drop(columns=['price_num', 'match_score']).to_dict(orient='records')

            if not request.session.session_key:
                request.session.create()

            request.session['quiz_data'] = {
                'weight': weight,
                'budget': budget,
                'experience': experience,
                'recommended_oz': recommended_oz,
            }

            UserQuizResult.objects.create(
                session_key=request.session.session_key,
                weight=weight,
                experience_level=experience,
                training_focus='general',
                budget=budget,
            )
    else:
        form = QuizForm()

    context = {
        'form': form,
        'recommendations': recommendations,
        'recommended_oz': recommended_oz,
    }
    return render(request, 'gear/quiz.html', context)