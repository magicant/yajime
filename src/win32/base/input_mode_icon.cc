// Copyright 2026 magicant.
// All rights reserved.
//
// Redistribution and use in source and binary forms, with or without
// modification, are permitted provided that the following conditions are
// met:
//
//     * Redistributions of source code must retain the above copyright
// notice, this list of conditions and the following disclaimer.
//     * Redistributions in binary form must reproduce the above
// copyright notice, this list of conditions and the following disclaimer
// in the documentation and/or other materials provided with the
// distribution.
//     * Neither the name of the copyright holder nor the names of its
// contributors may be used to endorse or promote products derived from
// this software without specific prior written permission.
//
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
// "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
// LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
// A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
// OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
// SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
// LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
// DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
// THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
// (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
// OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

#include "win32/base/input_mode_icon.h"

#include <wil/resource.h>
#include <windows.h>

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iterator>
#include <optional>
#include <vector>

namespace mozc {
namespace win32 {
namespace {

// The icon fonts of Windows 11 and Windows 10, in order of preference. Both
// have the same glyphs at the same code points.
// https://learn.microsoft.com/en-us/windows/apps/design/style/segoe-ui-symbol-font
constexpr const wchar_t* kIconFonts[] = {
    L"Segoe Fluent Icons",
    L"Segoe MDL2 Assets",
};

// Glyphs are drawn this many times larger and then reduced, because whether GDI
// antialiases small text depends on the font.
constexpr int kScale = 4;

constexpr wchar_t GetCodePoint(InputModeGlyph glyph) {
  switch (glyph) {
    case InputModeGlyph::kHiragana:
      return L'\uE986';  // FullHiragana
    case InputModeGlyph::kFullKatakana:
      return L'\uE987';  // FullKatakana
    case InputModeGlyph::kHalfKatakana:
      return L'\uE988';  // HalfKatakana
    case InputModeGlyph::kFullAlphanumeric:
      return L'\uE97F';  // FullAlpha
    case InputModeGlyph::kHalfAlphanumeric:
    case InputModeGlyph::kDirect:
      return L'\uE97E';  // HalfAlpha
    case InputModeGlyph::kDisabled:
      return L'\uE711';  // Cancel
  }
  return L'\0';
}

// Selects |font_name| into |dc|. Returns null if GDI has substituted another
// font or the font does not have |glyph|.
wil::unique_hfont CreateFontWithGlyph(HDC dc, const wchar_t* font_name,
                                      wchar_t glyph, int em_size) {
  wil::unique_hfont font(::CreateFontW(
      -em_size, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET,
      OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY,
      DEFAULT_PITCH | FF_DONTCARE, font_name));
  if (!font) {
    return nullptr;
  }

  const auto old_font = wil::SelectObject(dc, font.get());
  wchar_t actual_name[LF_FACESIZE] = {};
  if (::GetTextFaceW(dc, std::size(actual_name), actual_name) == 0 ||
      ::lstrcmpiW(actual_name, font_name) != 0) {
    return nullptr;
  }
  WORD index = 0xffff;
  if (::GetGlyphIndicesW(dc, &glyph, 1, &index, GGI_MARK_NONEXISTING_GLYPHS) ==
          GDI_ERROR ||
      index == 0xffff) {
    return nullptr;
  }
  return font;
}

// Creates a top-down 32-bit bitmap of |size| x |size| pixels.
wil::unique_hbitmap CreateBitmap32(int size, uint32_t*& pixels) {
  BITMAPINFO info = {};
  info.bmiHeader.biSize = sizeof(info.bmiHeader);
  info.bmiHeader.biWidth = size;
  info.bmiHeader.biHeight = -size;
  info.bmiHeader.biPlanes = 1;
  info.bmiHeader.biBitCount = 32;
  info.bmiHeader.biCompression = BI_RGB;
  return wil::unique_hbitmap(
      ::CreateDIBSection(nullptr, &info, DIB_RGB_COLORS,
                         reinterpret_cast<void**>(&pixels), nullptr, 0));
}

}  // namespace

wil::unique_hicon CreateGlyphIcon(const wchar_t* font_name, wchar_t glyph,
                                  bool with_underscore, int size,
                                  COLORREF color) {
  if (size <= 0 || size > 256) {
    return nullptr;
  }

  wil::unique_hdc dc(::CreateCompatibleDC(nullptr));
  if (!dc) {
    return nullptr;
  }

  const int canvas_size = size * kScale;
  const int em_size = with_underscore ? canvas_size * 3 / 4 : canvas_size;
  const wil::unique_hfont font =
      CreateFontWithGlyph(dc.get(), font_name, glyph, em_size);
  if (!font) {
    return nullptr;
  }

  uint32_t* canvas_pixels = nullptr;
  const wil::unique_hbitmap canvas = CreateBitmap32(canvas_size, canvas_pixels);
  uint32_t* pixels = nullptr;
  const wil::unique_hbitmap color_bitmap = CreateBitmap32(size, pixels);
  if (!canvas || !color_bitmap) {
    return nullptr;
  }

  // Draw in white on black, so that the brightness of each pixel tells how much
  // of it is covered. GDI does not write the alpha channel.
  {
    const auto old_bitmap = wil::SelectObject(dc.get(), canvas.get());
    const auto old_font = wil::SelectObject(dc.get(), font.get());
    const RECT rect = {0, 0, canvas_size, canvas_size};
    ::FillRect(dc.get(), &rect,
               static_cast<HBRUSH>(::GetStockObject(BLACK_BRUSH)));
    ::SetBkMode(dc.get(), TRANSPARENT);
    ::SetTextColor(dc.get(), RGB(0xff, 0xff, 0xff));

    TEXTMETRICW metrics = {};
    SIZE extent = {};
    if (!::GetTextMetricsW(dc.get(), &metrics) ||
        !::GetTextExtentPoint32W(dc.get(), &glyph, 1, &extent)) {
      return nullptr;
    }
    int x = (canvas_size - extent.cx) / 2;
    int y = (canvas_size - metrics.tmHeight) / 2;
    if (with_underscore) {
      // Align the glyph to the bottom right without its right margin, to make
      // room for the underscore.
      ABC abc = {};
      if (!::GetCharABCWidthsW(dc.get(), glyph, glyph, &abc)) {
        return nullptr;
      }
      x = canvas_size - extent.cx + abc.abcC;
      y = canvas_size - metrics.tmHeight;
      const int thickness = std::max(1, size / 16) * kScale;
      const RECT underscore = {0, canvas_size - thickness,
                               size * 3 / 8 * kScale, canvas_size};
      ::FillRect(dc.get(), &underscore,
                 static_cast<HBRUSH>(::GetStockObject(WHITE_BRUSH)));
    }
    if (!::ExtTextOutW(dc.get(), x, y, 0, nullptr, &glyph, 1, nullptr)) {
      return nullptr;
    }
    ::GdiFlush();
  }

  // Turn the average brightness into the alpha channel. The mask is only used
  // where the alpha channel is not supported. Each line of the mask is aligned
  // to 2 bytes, and 1 means transparent. Transparent pixels must be 0, because
  // they are combined with the background by XOR in that case.
  const uint32_t rgb =
      (GetRValue(color) << 16) | (GetGValue(color) << 8) | GetBValue(color);
  const size_t mask_stride = (size + 15) / 16 * 2;
  std::vector<uint8_t> mask(mask_stride * size, 0);
  for (int y = 0; y < size; ++y) {
    for (int x = 0; x < size; ++x) {
      uint32_t sum = 0;
      for (int dy = 0; dy < kScale; ++dy) {
        for (int dx = 0; dx < kScale; ++dx) {
          sum +=
              canvas_pixels[(y * kScale + dy) * canvas_size + x * kScale + dx] &
              0xff;
        }
      }
      const uint32_t alpha = sum / (kScale * kScale);
      if (alpha != 0) {
        pixels[y * size + x] = (alpha << 24) | rgb;
      } else {
        mask[y * mask_stride + x / 8] |= 0x80 >> (x % 8);
      }
    }
  }
  const wil::unique_hbitmap mask_bitmap(
      ::CreateBitmap(size, size, 1, 1, mask.data()));
  if (!mask_bitmap) {
    return nullptr;
  }

  ICONINFO icon_info = {};
  icon_info.fIcon = TRUE;
  icon_info.hbmColor = color_bitmap.get();
  icon_info.hbmMask = mask_bitmap.get();
  return wil::unique_hicon(::CreateIconIndirect(&icon_info));
}

wil::unique_hicon CreateInputModeIcon(InputModeGlyph glyph, int size,
                                      COLORREF color) {
  // Microsoft IME uses the same icon for these two modes, but they need to be
  // told apart because keys work differently.
  const bool with_underscore = glyph == InputModeGlyph::kHalfAlphanumeric;
  for (const wchar_t* font_name : kIconFonts) {
    wil::unique_hicon icon = CreateGlyphIcon(font_name, GetCodePoint(glyph),
                                             with_underscore, size, color);
    if (icon) {
      return icon;
    }
  }
  return nullptr;
}

std::optional<COLORREF> GetTaskbarTextColor() {
  HIGHCONTRASTW high_contrast = {};
  high_contrast.cbSize = sizeof(high_contrast);
  if (::SystemParametersInfoW(SPI_GETHIGHCONTRAST, sizeof(high_contrast),
                              &high_contrast, 0) &&
      (high_contrast.dwFlags & HCF_HIGHCONTRASTON) != 0) {
    return ::GetSysColor(COLOR_WINDOWTEXT);
  }

  // This is the "Windows mode" of the color settings, which is separate from
  // the "app mode" (AppsUseLightTheme).
  DWORD light = 0;
  DWORD num_bytes = sizeof(light);
  if (::RegGetValueW(
          HKEY_CURRENT_USER,
          L"Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",
          L"SystemUsesLightTheme", RRF_RT_REG_DWORD, nullptr, &light,
          &num_bytes) != ERROR_SUCCESS) {
    return std::nullopt;
  }
  return light != 0 ? RGB(0x00, 0x00, 0x00) : RGB(0xff, 0xff, 0xff);
}

}  // namespace win32
}  // namespace mozc
