from urllib.parse import quote

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import F, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET

from .models import Category, Product, ProductImage


# Перенаправляет главную страницу на язык, выбранный посетителем.
def home_redirect(request):
    language = request.session.get("catalog_language", "ru")
    if language not in {"ru", "uz"}:
        language = "ru"
    return redirect("catalog:product_list", language=language)


# Готовит общие для шаблонов подписи и признак выбранного языка.
def _language_context(language):
    return {
        "language": language,
        "is_uzbek": language == "uz",
        "language_label": "O‘zbekcha" if language == "uz" else "Русский",
    }


# Показывает опубликованные торты с фильтром по категории и страницами.
def product_list(request, language, category_slug=None):
    if language not in {"ru", "uz"}:
        return redirect("catalog:product_list", language="ru")
    request.session["catalog_language"] = language
    products = (
        Product.objects.filter(is_published=True, is_deleted=False, category__is_active=True)
        .select_related("category")
        .prefetch_related(
            Prefetch("images", queryset=ProductImage.objects.order_by("-is_primary", "sort_order", "id"))
        )
        .order_by("sort_order", "-created_at")
    )
    categories = Category.objects.filter(is_active=True)
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(categories, slug=category_slug)
        products = products.filter(category=selected_category)
    page = Paginator(products, 12).get_page(request.GET.get("page"))
    context = {
        **_language_context(language),
        "products": page,
        "page_obj": page,
        "categories": categories,
        "selected_category": selected_category,
        "meta_description": (
            ((selected_category.description_uz if language == "uz" else selected_category.description_ru) if selected_category else "")
            or ("Shakhzoda's_cake buyurtma asosida tayyorlanadigan tortlari." if language == "uz" else "Авторские торты Shakhzoda's_cake, приготовленные под заказ.")
        )[:155],
        "canonical_url": request.build_absolute_uri(request.path),
        "alternate_ru": request.build_absolute_uri(reverse("catalog:category", kwargs={"language": "ru", "category_slug": category_slug})) if category_slug else request.build_absolute_uri(reverse("catalog:product_list", kwargs={"language": "ru"})),
        "alternate_uz": request.build_absolute_uri(reverse("catalog:category", kwargs={"language": "uz", "category_slug": category_slug})) if category_slug else request.build_absolute_uri(reverse("catalog:product_list", kwargs={"language": "uz"})),
    }
    return render(request, "catalog/product_list.html", context)


# Показывает карточку торта и один раз за сессию увеличивает счётчик просмотров.
@require_GET
def product_detail(request, language, slug):
    if language not in {"ru", "uz"}:
        return redirect("catalog:product_detail", language="ru", slug=slug)
    request.session["catalog_language"] = language
    product = get_object_or_404(
        Product.objects.filter(is_published=True, is_deleted=False, category__is_active=True)
        .select_related("category")
        .prefetch_related(
            Prefetch("images", queryset=ProductImage.objects.order_by("-is_primary", "sort_order", "id"))
        ),
        slug=slug,
    )

    seen_ids = set(request.session.get("viewed_products", []))
    if product.pk not in seen_ids:
        Product.objects.filter(pk=product.pk).update(views=F("views") + 1)
        seen_ids.add(product.pk)
        request.session["viewed_products"] = list(seen_ids)
        product.views += 1

    is_uzbek = language == "uz"
    product_name = product.name_uz if is_uzbek else product.name_ru
    product_description = product.description_uz if is_uzbek else product.description_ru
    price = f"{product.price:,.0f}".replace(",", " ")
    if is_uzbek:
        message = f"Assalomu aleykum! «{product_name}» tortiga buyurtma bermoqchiman. Narxi: {price} so‘m. Havola: {request.build_absolute_uri()}"
    else:
        message = f"Добрый день! Хочу заказать торт «{product_name}». Стоимость: {price} сум. Ссылка на товар: {request.build_absolute_uri()}"
    username = getattr(settings, "TELEGRAM_USERNAME", "").strip().lstrip("@")
    telegram_url = f"https://t.me/{username}?text={quote(message, safe='')}" if username else ""
    context = {
        **_language_context(language),
        "product": product,
        "product_name": product_name,
        "product_description": product_description,
        "telegram_url": telegram_url,
        "meta_description": product_description[:155],
        "canonical_url": request.build_absolute_uri(request.path),
        "alternate_ru": request.build_absolute_uri(reverse("catalog:product_detail", kwargs={"language": "ru", "slug": slug})),
        "alternate_uz": request.build_absolute_uri(reverse("catalog:product_detail", kwargs={"language": "uz", "slug": slug})),
    }
    return render(request, "catalog/product_detail.html", context)


# Сохраняет язык сайта и возвращает посетителя на прошлую страницу.
def set_language(request, language):
    if language in {"ru", "uz"}:
        request.session["catalog_language"] = language
    referer = request.META.get("HTTP_REFERER", "")
    if referer and url_has_allowed_host_and_scheme(referer, allowed_hosts={request.get_host()}):
        return redirect(referer)
    return redirect("catalog:product_list", language=request.session.get("catalog_language", "ru"))
