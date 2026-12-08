// Hook for converting Movie\Great.avi (the ending movie) at install time.
// Great.avi is Indeo 3.2, which modern Windows can't play. Setup installs the original file, then has the converter
// write a converted copy next to it and swaps it in. If the converter throws, the original stays and Setup reports a
// warning; the install itself does not fail.
using System;
using System.IO;
using BistroEnglish.Video;

namespace BistroSetup
{
    public interface IMovieConverter
    {
        // Read the AVI at srcPath and write the converted AVI to dstPath (a new file). progress: 0..100. Throw on failure.
        void Convert(string srcPath, string dstPath, Action<int> progress);
    }

    public static class MovieHook
    {
        // Installed path of the movie, relative to the game folder (as in manifests/b1_tw_gold.csv).
        public const string MoviePath = "Movie/Great.avi";
        public const int ExpectedFrames = 204;

        // null = install the original movie unchanged.
        public static IMovieConverter Create()
        {
            return new IndeoToVideo1();
        }
    }

    // Indeo 3 -> Microsoft Video 1 (installer/MovieConvert.cs, Indeo3.cs, Video1Enc.cs, AviIO.cs).
    class IndeoToVideo1 : IMovieConverter
    {
        public void Convert(string srcPath, string dstPath, Action<int> progress)
        {
            if (!IndeoMovieConverter.IsIndeo3(srcPath)) throw new InvalidDataException("the movie is not Indeo 3");
            MovieConvertResult r = IndeoMovieConverter.Convert(srcPath, dstPath, null,
                delegate(int done, int total) { if (total > 0) progress((int)(done * 100L / total)); });
            if (r.VideoFrames != MovieHook.ExpectedFrames || IndeoMovieConverter.IsIndeo3(dstPath))
                throw new InvalidDataException("the converted movie has " + r.VideoFrames + " frames, expected " + MovieHook.ExpectedFrames);
        }
    }
}
