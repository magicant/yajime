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

#include <cstdint>
#include <string>
#include <vector>

#include "base/win32/wide_char.h"
#include "base/win32/win_font_test_helper.h"
#include "testing/gunit.h"

namespace mozc {
namespace win32 {
namespace {

class InputModeIconTest : public testing::Test {
 public:
  static void SetUpTestSuite() { WinFontTestHelper::Initialize(); }
  static void TearDownTestSuite() { WinFontTestHelper::Uninitialize(); }

 protected:
  static std::wstring GetTestFontName() {
    return Utf8ToWide(WinFontTestHelper::GetTestFontName());
  }
};

// Returns the pixels of |icon| as top-down 0xAARRGGBB values.
std::vector<uint32_t> GetPixels(const wil::unique_hicon& icon, int size) {
  ICONINFO icon_info = {};
  if (!::GetIconInfo(icon.get(), &icon_info)) {
    return {};
  }
  const wil::unique_hbitmap color(icon_info.hbmColor);
  const wil::unique_hbitmap mask(icon_info.hbmMask);
  if (!color || !mask) {
    return {};
  }

  BITMAPINFO info = {};
  info.bmiHeader.biSize = sizeof(info.bmiHeader);
  info.bmiHeader.biWidth = size;
  info.bmiHeader.biHeight = -size;
  info.bmiHeader.biPlanes = 1;
  info.bmiHeader.biBitCount = 32;
  info.bmiHeader.biCompression = BI_RGB;
  std::vector<uint32_t> pixels(size * size);
  const wil::unique_hdc dc(::CreateCompatibleDC(nullptr));
  if (::GetDIBits(dc.get(), color.get(), 0, size, pixels.data(), &info,
                  DIB_RGB_COLORS) != size) {
    return {};
  }
  return pixels;
}

TEST_F(InputModeIconTest, CreateGlyphIcon) {
  constexpr int kSize = 32;
  const wil::unique_hicon icon = CreateGlyphIcon(
      GetTestFontName().c_str(), L'A', false, kSize, RGB(0x12, 0x34, 0x56));
  ASSERT_TRUE(icon);
  const std::vector<uint32_t> pixels = GetPixels(icon, kSize);
  ASSERT_EQ(pixels.size(), kSize * kSize);

  int num_opaque = 0;
  int num_transparent = 0;
  for (const uint32_t pixel : pixels) {
    const uint32_t alpha = pixel >> 24;
    if (alpha == 0) {
      ++num_transparent;
      continue;
    }
    // There must be no outline or background in another color.
    EXPECT_EQ(pixel & 0xffffff, 0x123456);
    if (alpha == 0xff) {
      ++num_opaque;
    }
  }
  EXPECT_GT(num_opaque, 0);
  EXPECT_GT(num_transparent, 0);
}

TEST_F(InputModeIconTest, CreateGlyphIconWithUnderscore) {
  constexpr int kSize = 32;
  const wil::unique_hicon icon = CreateGlyphIcon(
      GetTestFontName().c_str(), L'A', true, kSize, RGB(0, 0, 0));
  ASSERT_TRUE(icon);
  const std::vector<uint32_t> pixels = GetPixels(icon, kSize);
  ASSERT_EQ(pixels.size(), kSize * kSize);
  EXPECT_EQ(pixels[kSize * (kSize - 1)], 0xff000000);  // bottom left
  EXPECT_EQ(pixels[0] >> 24, 0);                       // top left
}

TEST_F(InputModeIconTest, CreateGlyphIconWithUnavailableFont) {
  EXPECT_FALSE(CreateGlyphIcon(L"No Such Font", L'A', false, 16, RGB(0, 0, 0)));
}

TEST_F(InputModeIconTest, CreateGlyphIconWithInvalidSize) {
  EXPECT_FALSE(
      CreateGlyphIcon(GetTestFontName().c_str(), L'A', false, 0, RGB(0, 0, 0)));
}

}  // namespace
}  // namespace win32
}  // namespace mozc
